def carrito_cantidad(request):
    carrito = request.session.get('carrito', {})
    if not isinstance(carrito, dict):
        return {'carrito_cantidad': 0}

    cantidad = sum(
        valor
        for valor in carrito.values()
        if isinstance(valor, int) and not isinstance(valor, bool) and valor > 0
    )
    return {'carrito_cantidad': cantidad}
