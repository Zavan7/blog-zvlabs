"""Testes das seções do blog e dos e-books.

English:
    Tests of the blog sections and e-books.
"""

from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from blog.models import Assunto, Ebook, Post
from blog.tests.base import criar_assunto, criar_post, criar_usuario


class SecoesTests(TestCase):
    """Cada seção mostra só os próprios posts.

    English:
        Each section shows only its own posts.
    """

    autor: User
    assunto: Assunto
    noticia: Post
    rpa: Post
    zvlabs: Post

    @classmethod
    def setUpTestData(cls):
        """Cria um post por seção, em dias seguidos, e um rascunho.

        English:
            Creates one post per section, on consecutive days, and a draft.
        """
        cls.autor = criar_usuario("vitor", superuser=True)
        cls.assunto = criar_assunto("Python", "python")
        posts = []
        for dias, secao in enumerate(Post.Secao.values):
            posts.append(
                criar_post(
                    cls.autor,
                    slug=f"post-{secao}",
                    secao=secao,
                    publicado_em=timezone.now() - timedelta(days=dias + 1),
                )
            )
        cls.noticia, cls.rpa, cls.zvlabs = posts
        cls.rpa.assuntos.add(cls.assunto)
        criar_post(
            cls.autor,
            slug="rascunho",
            secao=Post.Secao.RPA,
            publicado=False,
        )

    def test_cada_secao_so_mostra_os_seus(self):
        """A lista de cada rota traz só os posts publicados da seção.

        English:
            Each route's list has only the section's published posts.
        """
        for rota, post in [
            ("post_list", self.noticia),
            ("rpa_list", self.rpa),
            ("zvlabs_list", self.zvlabs),
        ]:
            with self.subTest(rota=rota):
                resposta = self.client.get(reverse(rota))
                self.assertEqual(list(resposta.context["posts"]), [post])
                self.assertContains(
                    resposta,
                    f'href="{reverse(rota)}" aria-current="page"',
                )

    def test_filtros_so_da_secao(self):
        """Assunto usado só em RPA não vira filtro em Notícias.

        English:
            A topic used only in RPA is not a filter in News.
        """
        resposta = self.client.get(reverse("post_list"))
        self.assertEqual(list(resposta.context["assuntos"]), [])
        resposta = self.client.get(
            reverse("rpa_list"), {"assunto": self.assunto.slug}
        )
        self.assertEqual(list(resposta.context["posts"]), [self.rpa])

    def test_assunto_inexistente_404_nas_secoes(self):
        """Assunto desconhecido devolve 404 também nas outras seções.

        English:
            An unknown topic also returns 404 in the other sections.
        """
        for rota in ["rpa_list", "zvlabs_list"]:
            resposta = self.client.get(reverse(rota), {"assunto": "nada"})
            self.assertEqual(resposta.status_code, 404)

    def test_post_aponta_para_a_sua_secao(self):
        """O post volta para a seção e só tem vizinhos dela.

        English:
            The post links back to its section and only has its neighbours.
        """
        resposta = self.client.get(self.rpa.get_absolute_url())
        self.assertContains(resposta, "Voltar para RPA")
        self.assertContains(resposta, f"{reverse('rpa_list')}#posts")
        self.assertIsNone(resposta.context["anterior"])
        self.assertIsNone(resposta.context["proximo"])


class EbooksTests(TestCase):
    """E-books na página da ZV Labs.

    English:
        E-books on the ZV Labs page.
    """

    def test_sem_ebook_esconde_a_area(self):
        """Sem e-book cadastrado, a área não aparece.

        English:
            With no e-book registered, the area is hidden.
        """
        resposta = self.client.get(reverse("zvlabs_list"))
        self.assertNotContains(resposta, 'id="ebooks"')

    def test_mostra_na_ordem_com_link_opcional(self):
        """E-books seguem a ordem, e só quem tem link vira link.

        English:
            E-books follow the order, and only those with a link are links.
        """
        Ebook.objects.create(titulo="Guia B", descricao="B", ordem=2)
        Ebook.objects.create(
            titulo="Guia A",
            descricao="A",
            ordem=1,
            situacao=Ebook.Situacao.PRONTO,
            link="https://exemplo.com/guia-a",
        )
        resposta = self.client.get(reverse("zvlabs_list"))
        self.assertEqual(
            [str(e) for e in resposta.context["ebooks"]],
            ["Guia A", "Guia B"],
        )
        self.assertContains(resposta, "https://exemplo.com/guia-a")
        self.assertContains(resposta, "Em produção")
        self.assertContains(
            resposta, '<h3 class="post-titulo">Guia B</h3>', html=True
        )

    def test_ebooks_so_na_zvlabs(self):
        """Notícias e RPA não mostram e-books.

        English:
            News and RPA do not show e-books.
        """
        Ebook.objects.create(titulo="Guia A", descricao="A")
        for rota in ["post_list", "rpa_list"]:
            self.assertNotContains(self.client.get(reverse(rota)), "Guia A")
