from django.db import migrations


# Catálogo inicial guardado en la migración para poblar bases de datos nuevas.
PRODUCTOS_INICIALES = [
    {
        'id': 1,
        'nombre': 'Melisa',
        'categoria': 'Hierbas para infusión',
        'precio': 3990,
        'stock': 15,
        'descripcion': 'Hojas de melisa deshidratadas para preparar infusiones.',
    },
    {
        'id': 2,
        'nombre': 'Manzanilla',
        'categoria': 'Hierbas para infusión',
        'precio': 2990,
        'stock': 20,
        'descripcion': 'Flores de manzanilla seleccionadas.',
    },
    {
        'id': 3,
        'nombre': 'Valeriana',
        'categoria': 'Hierbas naturales',
        'precio': 4990,
        'stock': 8,
        'descripcion': 'Raíz de valeriana deshidratada.',
    },
    {
        'id': 4,
        'nombre': 'Lavanda',
        'categoria': 'Hierbas aromáticas',
        'precio': 3590,
        'stock': 0,
        'descripcion': 'Flores secas de lavanda.',
    },
    {
        'id': 5,
        'nombre': 'Menta',
        'categoria': 'Hierbas para infusión',
        'precio': 2590,
        'stock': 11,
        'descripcion': 'Hojas de menta deshidratadas.',
    },
    {
        'id': 6,
        'nombre': 'Boldo',
        'categoria': 'Hierbas naturales',
        'precio': 3290,
        'stock': 10,
        'descripcion': 'Hojas de boldo para preparar infusiones.',
    },
]


def cargar_productos(apps, schema_editor):
    # Se usa el modelo histórico de esta migración para insertar en SQLite.
    Producto = apps.get_model('HerboNatura', 'Producto')
    base_datos = schema_editor.connection.alias
    Producto.objects.using(base_datos).bulk_create(
        Producto(**producto) for producto in PRODUCTOS_INICIALES
    )


def eliminar_productos_iniciales(apps, schema_editor):
    Producto = apps.get_model('HerboNatura', 'Producto')
    base_datos = schema_editor.connection.alias
    Producto.objects.using(base_datos).filter(
        pk__in=[producto['id'] for producto in PRODUCTOS_INICIALES]
    ).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('HerboNatura', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(cargar_productos, eliminar_productos_iniciales),
    ]
