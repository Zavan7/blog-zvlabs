"""Textos de abertura de cada seção do blog.

English:
    Opening texts of each blog section.
"""

from dataclasses import dataclass

from blog.models import Post


@dataclass(frozen=True)
class Abertura:
    """Textos do topo da página de uma seção.

    English:
        Texts at the top of a section page.
    """

    chamada: str
    apoio: str
    rotulo: str


ABERTURAS: dict[str, Abertura] = {
    Post.Secao.NOTICIAS: Abertura(
        chamada="O mundo tech, direto ao ponto.",
        apoio=(
            "As notícias de tecnologia que importam para quem programa, "
            "resumidas em português."
        ),
        rotulo="Notícias",
    ),
    Post.Secao.RPA: Abertura(
        chamada="Robôs RPA na prática.",
        apoio=(
            "Automação com Python: o que funcionou, o que quebrou e por quê."
        ),
        rotulo="Posts",
    ),
    Post.Secao.ZVLABS: Abertura(
        chamada="Por dentro da ZV Labs.",
        apoio=(
            "Como anda o desenvolvimento do Maestro e dos outros projetos, "
            "e os e-books da série Guia Absoluto."
        ),
        rotulo="Andamento",
    ),
}
