"""Views públicas do blog: seções, post, comentário e inscrição.

Publicar posts e moderar comentários acontece só no admin, pelo dono do
blog. Toda ação que altera dados aqui é POST.

English:
    Public blog views: sections, post, comment and subscription.

    Publishing posts and moderating comments only happen in the admin, by
    the blog owner. Every data-changing action here is POST.
"""

import uuid
from typing import Any

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import (
    require_GET,
    require_http_methods,
    require_POST,
)

from blog import services
from blog.forms import ComentarioForm
from blog.models import Assunto, Comentario, Ebook, Inscrito, Post
from blog.secoes import ABERTURAS
from blog.tipos import RequisicaoAutenticada


@require_GET
def post_list(request: HttpRequest) -> HttpResponse:
    """Mostra a página inicial, com as notícias do mundo tech.

    Args:
        request: requisição atual.

    Returns:
        A página da seção de notícias.

    English:
        Shows the home page, with the tech world news.

        Args:
            request: current request.

        Returns:
            The news section page.
    """
    return _pagina_secao(request, Post.Secao.NOTICIAS)


@require_GET
def rpa_list(request: HttpRequest) -> HttpResponse:
    """Mostra os posts sobre RPA.

    Args:
        request: requisição atual.

    Returns:
        A página da seção de RPA.

    English:
        Shows the posts about RPA.

        Args:
            request: current request.

        Returns:
            The RPA section page.
    """
    return _pagina_secao(request, Post.Secao.RPA)


@require_GET
def zvlabs_list(request: HttpRequest) -> HttpResponse:
    """Mostra o andamento da ZV Labs e os e-books.

    Args:
        request: requisição atual.

    Returns:
        A página da seção da ZV Labs.

    English:
        Shows the ZV Labs progress and the e-books.

        Args:
            request: current request.

        Returns:
            The ZV Labs section page.
    """
    return _pagina_secao(
        request, Post.Secao.ZVLABS, {"ebooks": Ebook.objects.all()}
    )


@require_GET
def post_detail(request: HttpRequest, slug: str) -> HttpResponse:
    """Mostra um post publicado e seus comentários aprovados.

    Rascunho e post agendado devolvem 404, inclusive para quem adivinhar o
    endereço.

    Args:
        request: requisição atual.
        slug: identificador do post na URL.

    Returns:
        A página do post.

    Raises:
        Http404: se o post não existe ou não está publicado.

    English:
        Shows a published post and its approved comments.

        Drafts and scheduled posts return 404, even for someone who guesses
        the address.

        Args:
            request: current request.
            slug: post identifier in the URL.

        Returns:
            The post page.

        Raises:
            Http404: if the post does not exist or is not published.
    """
    post = get_object_or_404(
        Post.objects.publicados().select_related("autor"), slug=slug
    )
    return _pagina_post(request, post, ComentarioForm())


@login_required
@require_POST
def comment_create(request: RequisicaoAutenticada, slug: str) -> HttpResponse:
    """Recebe um comentário e o deixa pendente de moderação.

    Args:
        request: requisição de uma pessoa logada.
        slug: identificador do post comentado.

    Returns:
        Redirecionamento para o post, ou a página do post com os erros do
        formulário.

    English:
        Receives a comment and leaves it awaiting moderation.

        Args:
            request: request from a logged-in person.
            slug: commented post identifier.

        Returns:
            Redirect to the post, or the post page with the form errors.
    """
    post = get_object_or_404(Post.objects.publicados(), slug=slug)
    form = ComentarioForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Não foi possível enviar o comentário.")
        return _pagina_post(request, post, form, status=400)
    services.comentar(post, request.user, form.cleaned_data["texto"])
    messages.success(
        request,
        "Comentário enviado. Ele aparece aqui depois de aprovado.",
    )
    return redirect(post)


@login_required
@require_POST
def subscribe(request: RequisicaoAutenticada) -> HttpResponse:
    """Inscreve a pessoa logada para receber os posts novos por e-mail.

    Args:
        request: requisição de uma pessoa logada.

    Returns:
        Redirecionamento para a página de origem ou para a listagem.

    English:
        Subscribes the logged-in person to receive new posts by e-mail.

        Args:
            request: request from a logged-in person.

        Returns:
            Redirect to the origin page or to the list.
    """
    if not request.user.email:
        messages.error(
            request, "Não foi possível inscrever: sua conta não tem e-mail."
        )
        return redirect("post_list")
    services.inscrever(request.user)
    messages.success(
        request,
        f"Inscrição feita. Os posts novos vão para {request.user.email}.",
    )
    return redirect(_voltar_para(request))


@require_http_methods(["GET", "POST"])
def unsubscribe(request: HttpRequest, token: uuid.UUID) -> HttpResponse:
    """Confirma (GET) e cancela (POST) a inscrição do link do e-mail.

    O link do e-mail abre uma página de confirmação em vez de cancelar
    direto, porque leitores de e-mail e antivírus visitam links sozinhos.

    Args:
        request: requisição atual (não precisa de login).
        token: token de cancelamento do inscrito.

    Returns:
        A página de confirmação, ou o redirecionamento após cancelar.

    Raises:
        Http404: se o token não existe.

    English:
        Confirms (GET) and cancels (POST) the subscription from the e-mail
        link.

        The e-mail link opens a confirmation page instead of cancelling
        right away, because mail readers and antivirus visit links on
        their own.

        Args:
            request: current request (no login needed).
            token: subscriber unsubscribe token.

        Returns:
            The confirmation page, or the redirect after cancelling.

        Raises:
            Http404: if the token does not exist.
    """
    if request.method == "POST":
        try:
            services.cancelar_inscricao(token)
        except services.InscricaoInexistente as erro:
            raise Http404("Inscrição não encontrada.") from erro
        messages.success(request, "Inscrição cancelada.")
        return redirect("post_list")
    inscrito = get_object_or_404(
        Inscrito.objects.select_related("usuario"), token=token
    )
    return render(
        request, "blog/unsubscribe_confirm.html", {"inscrito": inscrito}
    )


def _pagina_secao(
    request: HttpRequest,
    secao: Post.Secao,
    extra: dict[str, Any] | None = None,
) -> HttpResponse:
    """Renderiza uma seção com seus posts, com filtro opcional por assunto.

    O filtro chega como ``?assunto=<slug>``. Assunto inexistente devolve
    404, para não mostrar uma lista vazia enganosa. Os filtros oferecidos
    são só os assuntos que têm post publicado nesta seção.

    Args:
        request: requisição atual.
        secao: seção mostrada.
        extra: dados que só esta seção tem.

    Returns:
        A página da seção.

    Raises:
        Http404: se o assunto não existe.

    English:
        Renders a section with its posts, with an optional topic filter.

        The filter arrives as ``?assunto=<slug>``. An unknown topic returns
        404, so a misleading empty list is never shown. Only topics with a
        published post in this section are offered as filters.

        Args:
            request: current request.
            secao: section shown.
            extra: data only this section has.

        Returns:
            The section page.

        Raises:
            Http404: if the topic does not exist.
    """
    da_secao = Post.objects.publicados().filter(secao=secao)
    posts = da_secao.prefetch_related("assuntos")
    assunto_atual: Assunto | None = None
    slug = request.GET.get("assunto", "").strip()
    if slug:
        assunto_atual = get_object_or_404(Assunto, slug=slug)
        posts = posts.filter(assuntos=assunto_atual)
    return render(
        request,
        "blog/post_list.html",
        {
            "posts": posts,
            "assuntos": Assunto.objects.filter(posts__in=da_secao).distinct(),
            "assunto_atual": assunto_atual,
            "secao_atual": secao,
            "abertura": ABERTURAS[secao],
            **(extra or {}),
        },
    )


def _pagina_post(
    request: HttpRequest,
    post: Post,
    form: ComentarioForm,
    status: int = 200,
) -> HttpResponse:
    """Renderiza a página do post com os comentários aprovados.

    Usada pela página do post e pelo envio de comentário com erro, para
    as duas mostrarem a mesma coisa. Também busca o post anterior e o
    próximo da mesma seção (pela data de publicação) para a navegação
    do rodapé.

    Args:
        request: requisição atual.
        post: post publicado.
        form: formulário de comentário (vazio ou com erros).
        status: código HTTP da resposta.

    Returns:
        A página do post.

    English:
        Renders the post page with the approved comments.

        Used by the post page and by a comment submission with errors, so
        both show the same thing. It also fetches the previous and next
        posts of the same section (by publication date) for the footer
        navigation.

        Args:
            request: current request.
            post: published post.
            form: comment form (empty or with errors).
            status: HTTP status code of the response.

        Returns:
            The post page.
    """
    comentarios = (
        post.comentarios.filter(status=Comentario.Status.APROVADO)
        .select_related("autor")
        .prefetch_related("autor__socialaccount_set")
    )
    # Posts publicados juntos ("Publicar agora") têm a mesma data; o pk
    # desempata, senão um pularia o outro na navegação.
    publicados = Post.objects.publicados().filter(secao=post.secao)
    mesma_data = Q(publicado_em=post.publicado_em)
    anterior = (
        publicados.filter(
            Q(publicado_em__lt=post.publicado_em)
            | mesma_data & Q(pk__lt=post.pk)
        )
        .order_by("-publicado_em", "-pk")
        .first()
    )
    proximo = (
        publicados.filter(
            Q(publicado_em__gt=post.publicado_em)
            | mesma_data & Q(pk__gt=post.pk)
        )
        .order_by("publicado_em", "pk")
        .first()
    )
    return render(
        request,
        "blog/post_detail.html",
        {
            "post": post,
            "secao_atual": post.secao,
            "comentarios": comentarios,
            "form": form,
            "anterior": anterior,
            "proximo": proximo,
        },
        status=status,
    )


def _voltar_para(request: HttpRequest) -> str:
    r"""Retorna o caminho de volta enviado pelo formulário, se for seguro.

    Só aceita endereços deste site, para o campo ``next`` não virar um
    redirecionamento para outro. A checagem do Django cobre truques como
    ``//site`` e ``/\site``, que o navegador trata como outro domínio.

    Args:
        request: requisição atual.

    Returns:
        O caminho informado, ou ``/``.

    English:
        Returns the way-back path sent by the form, if it is safe.

        Only addresses on this site are accepted, so the ``next`` field
        cannot become a redirect to another one. Django's check covers
        tricks like ``//site`` and ``/\site``, which the browser treats as
        another domain.

        Args:
            request: current request.

        Returns:
            The given path, or ``/``.
    """
    destino = request.POST.get("next", "")
    if url_has_allowed_host_and_scheme(
        destino,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return destino
    return "/"
