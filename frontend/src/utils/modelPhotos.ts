import * as THREE from 'three'
import { STLLoader } from 'three/addons/loaders/STLLoader.js'

export interface ModelPhoto {
  label: string
  slug: string
  dataUrl: string
}

const SIZE = 1080

// Ángulos de cámara (grados alrededor del modelo, altura relativa)
const ANGLES = [
  { label: 'Frente', slug: 'frente', azimuth: 0, elevation: 0.15 },
  { label: 'Tres cuartos', slug: 'tres-cuartos', azimuth: 35, elevation: 0.3 },
  { label: 'Lado', slug: 'lado', azimuth: 90, elevation: 0.15 },
  { label: 'Atrás', slug: 'atras', azimuth: 180, elevation: 0.15 },
]

function loadImage(src: string): Promise<HTMLImageElement> {
  return new Promise((resolve, reject) => {
    const img = new Image()
    img.onload = () => resolve(img)
    img.onerror = reject
    img.src = src
  })
}

/**
 * Renderiza el STL (Z hacia arriba, como sale del generador) desde 4 ángulos,
 * en cuadrado de 1080 px con el logo de Tonko en la esquina inferior derecha.
 */
export async function renderModelPhotos(stlUrl: string, modelColor: string, background: string): Promise<ModelPhoto[]> {
  const geometry = await new STLLoader().loadAsync(stlUrl)
  geometry.rotateX(-Math.PI / 2) // Z-arriba → Y-arriba de three.js
  geometry.computeBoundingBox()
  const box = geometry.boundingBox!
  const center = box.getCenter(new THREE.Vector3())
  geometry.translate(-center.x, -box.min.y, -center.z)
  const height = box.max.y - box.min.y
  const radius = box.getSize(new THREE.Vector3()).length() / 2

  const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true })
  renderer.setSize(SIZE, SIZE)
  renderer.setPixelRatio(1)
  const scene = new THREE.Scene()
  scene.background = new THREE.Color(background)
  scene.add(new THREE.HemisphereLight(0xffffff, 0x444444, 1.2))
  const key = new THREE.DirectionalLight(0xffffff, 1.6)
  const fill = new THREE.DirectionalLight(0xffffff, 0.5)
  scene.add(key, fill)
  scene.add(new THREE.Mesh(geometry, new THREE.MeshStandardMaterial({ color: modelColor, roughness: 0.55, metalness: 0 })))

  const camera = new THREE.PerspectiveCamera(30, 1, 0.1, radius * 20)
  const distance = radius / Math.sin(THREE.MathUtils.degToRad(15)) * 1.15
  const target = new THREE.Vector3(0, height / 2, 0)

  const logo = await loadImage('/brand/logo-color.png').catch(() => null)
  const canvas = document.createElement('canvas')
  canvas.width = SIZE
  canvas.height = SIZE
  const ctx = canvas.getContext('2d')!

  const photos: ModelPhoto[] = []
  for (const a of ANGLES) {
    const az = THREE.MathUtils.degToRad(a.azimuth)
    camera.position.set(Math.sin(az) * distance, height / 2 + distance * a.elevation, Math.cos(az) * distance)
    camera.lookAt(target)
    key.position.copy(camera.position).add(new THREE.Vector3(radius * 2, radius * 3, 0))
    fill.position.copy(camera.position).multiplyScalar(-1)
    renderer.render(scene, camera)

    ctx.drawImage(renderer.domElement, 0, 0)
    if (logo) {
      const w = 170
      const h = (logo.height / logo.width) * w
      ctx.drawImage(logo, SIZE - w - 40, SIZE - h - 40, w, h)
    }
    photos.push({ label: a.label, slug: a.slug, dataUrl: canvas.toDataURL('image/jpeg', 0.92) })
  }

  renderer.dispose()
  geometry.dispose()
  return photos
}
