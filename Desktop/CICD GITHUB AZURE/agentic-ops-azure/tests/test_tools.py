from app.tools import consultar_pedido, consultar_stock, crear_ticket, execute_tool


def test_pedido_existente():
    assert consultar_pedido("ped-1002")["estado"] == "en ruta"


def test_pedido_inexistente():
    assert "error" in consultar_pedido("PED-9999")


def test_stock_bajo_minimo():
    assert consultar_stock("SKU-104")["bajo_minimo"] is True


def test_crear_ticket_escribe_archivo(isolated_files):
    t = crear_ticket("Falla en cámara de frío", "P2")
    assert t["prioridad"] == "P2"
    assert (isolated_files / "tickets.jsonl").read_text().count("TCK-") == 1


def test_tool_desconocida():
    assert "error" in execute_tool("borrar_todo", {})


def test_calcular_envio():
    from app.tools import calcular_envio
    assert calcular_envio(300, "provincia")["costo_envio"] == 45
    assert calcular_envio(600, "lima")["costo_envio"] == 0
