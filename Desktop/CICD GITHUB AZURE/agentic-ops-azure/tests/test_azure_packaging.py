from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

def test_frontend_dockerfile_and_port():
    text = (ROOT / 'frontend/Dockerfile').read_text()
    assert 'EXPOSE 8080' in text
    assert 'streamlit run app.py' in text
    assert '0.0.0.0' in text

def test_dockerignore_protects_secrets():
    for name in ('.dockerignore', 'frontend/.dockerignore'):
        lines = (ROOT/name).read_text().splitlines()
        assert '.env' in lines and '.venv/' in lines

def test_frontend_local_port_and_demo_sku():
    text = (ROOT/'frontend/app.py').read_text()
    assert '127.0.0.1:8000' in text
    assert 'SKU-101' in text
    assert 'Tu operación, más simple' in text
    assert 'Consulta pedidos, stock y procedimientos internos desde un solo lugar.' in text

def test_frontend_incluye_gatitos_flotantes_accesibles():
    text = (ROOT/'frontend/app.py').read_text()
    assert 'class="cat-float one"' in text
    assert 'class="cat-float two"' in text
    assert 'class="pet-hug"' in text
    assert '<span class="dog">🐶</span><span class="cat">🐱</span>' in text
    assert 'aria-hidden="true"' in text
    assert '@media (prefers-reduced-motion: reduce)' in text
