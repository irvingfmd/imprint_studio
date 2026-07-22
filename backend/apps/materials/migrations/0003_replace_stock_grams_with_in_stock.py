"""
Quita el inventario en gramos (stock_grams, min_stock_grams) — decisión
explícita del usuario: sin báscula digital, llevar el peso exacto no era
realista. Se reemplaza por un simple in_stock (disponible/agotado), igual
que ya existe por color dentro de available_colors.
"""

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("materials", "0002_available_colors_in_stock"),
    ]

    operations = [
        migrations.AddField(
            model_name="material",
            name="in_stock",
            field=models.BooleanField(default=True),
        ),
        migrations.RemoveField(
            model_name="material",
            name="stock_grams",
        ),
        migrations.RemoveField(
            model_name="material",
            name="min_stock_grams",
        ),
    ]
