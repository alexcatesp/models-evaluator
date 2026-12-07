from textos.slugs import slug


def test_simple():
    assert slug("Hola Mundo") == "hola-mundo"
