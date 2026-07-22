"""
Convierte available_colors de una lista de strings a una lista de objetos
{"name": str, "in_stock": bool} — permite marcar cada color como disponible
o agotado por separado. Los colores existentes quedan como in_stock=True
(no había forma de saber su estado real antes de este cambio).
"""

from django.db import migrations


def forwards(apps, schema_editor):
    Material = apps.get_model("materials", "Material")
    for material in Material.objects.all():
        colors = material.available_colors or []
        if colors and isinstance(colors[0], str):
            material.available_colors = [{"name": c, "in_stock": True} for c in colors]
            material.save(update_fields=["available_colors"])


def backwards(apps, schema_editor):
    Material = apps.get_model("materials", "Material")
    for material in Material.objects.all():
        colors = material.available_colors or []
        if colors and isinstance(colors[0], dict):
            material.available_colors = [c["name"] for c in colors]
            material.save(update_fields=["available_colors"])


class Migration(migrations.Migration):
    dependencies = [
        ("materials", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]
