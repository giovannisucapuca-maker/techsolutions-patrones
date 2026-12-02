import pytest

from apps.catalogo.models import Categoria, Producto


@pytest.fixture
def producto():
    cat = Categoria.objects.create(nombre="Accesorios")
    return Producto.objects.create(codigo="T1", nombre="Mouse", categoria=cat,
                                   precio_base=50, stock=10, stock_minimo=5)


@pytest.mark.django_db
def test_rf6_stock_minimo_configurable_por_producto(producto):
    producto.stock_minimo = 12
    producto.save()
    producto.refresh_from_db()
    assert producto.stock_minimo == 12


@pytest.mark.django_db
@pytest.mark.parametrize("stock, bajo", [(4, True), (5, False), (10, False)])
def test_producto_detecta_stock_bajo_minimo(producto, stock, bajo):
    producto.stock = stock
    assert producto.esta_bajo_minimo() is bajo
