import re
import shutil
import tempfile
from io import BytesIO

from django.contrib.auth.models import User
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .forms import TAMANHO_MAXIMO_DOCUMENTO, TAMANHO_MAXIMO_FOTO, CadastroForm, EspecialistaForm, PerfilForm
from .models import Especialista

# pasta temporária para fotos e documentos dos testes (não suja a pasta media/ do projeto)
MEDIA_TESTE = tempfile.mkdtemp()

# dados de um cadastro válido, reaproveitados nos testes
DADOS_CADASTRO = {
    "nome_completo": "Maria Souza",
    "email": "maria@exemplo.com",
    "tipo": "Aluno",
    "password1": "TreinoForte2026",
    "password2": "TreinoForte2026",
}


def criar_usuario(email, tipo="Aluno"):
    user = User.objects.create_user(username=email, email=email, password="TreinoForte2026")
    user.perfil.tipo = tipo
    user.perfil.nome_completo = email.split("@")[0].title()
    user.perfil.save()
    return user


def dados_perfil(**alteracoes):
    dados = {
        "username": "maria",
        "nome_completo": "Maria Souza",
        "descricao": "Foco em constância",
        "nivel_conhecimento": "Intermediário",
        "publico": "on",
    }
    dados.update(alteracoes)
    return dados


def imagem_png():
    """Cria uma imagem PNG de verdade, na memória, para simular o upload."""
    arquivo = BytesIO()
    Image.new("RGB", (10, 10), "green").save(arquivo, "PNG")
    return SimpleUploadedFile("foto.png", arquivo.getvalue(), content_type="image/png")


def pdf(nome="registro.pdf"):
    return SimpleUploadedFile(nome, b"%PDF-1.4 documento de teste", content_type="application/pdf")


class CadastroTest(TestCase):
    """UC01 / RF001 / RF002 / RN001 / RN002."""

    def test_cadastro_cria_usuario_inativo_e_envia_email(self):
        resposta = self.client.post(reverse("contas:cadastro"), DADOS_CADASTRO)
        self.assertRedirects(resposta, reverse("contas:confirmar_email"))
        user = User.objects.get(email="maria@exemplo.com")
        self.assertFalse(user.is_active)  # RN002: inativa até confirmar
        self.assertEqual(user.perfil.tipo, "Aluno")  # o signal criou o perfil
        self.assertNotEqual(user.password, "TreinoForte2026")  # RNF001: senha salva como hash
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("/ativar/", mail.outbox[0].body)

    def test_email_repetido_mostra_erro(self):
        # RN001, com o e-mail em maiúsculas
        User.objects.create_user(username="maria@exemplo.com", email="maria@exemplo.com", password="x")
        resposta = self.client.post(reverse("contas:cadastro"), {**DADOS_CADASTRO, "email": "MARIA@exemplo.com"})
        self.assertContains(resposta, "Já existe uma conta com este e-mail.")
        self.assertEqual(User.objects.count(), 1)

    def test_link_valido_ativa_a_conta(self):
        self.client.post(reverse("contas:cadastro"), DADOS_CADASTRO)
        link = re.search(r"http://testserver(\S+)", mail.outbox[0].body).group(1)
        self.assertRedirects(self.client.get(link), reverse("login"))
        self.assertTrue(User.objects.get(email="maria@exemplo.com").is_active)

    def test_link_invalido_nao_ativa(self):
        self.client.post(reverse("contas:cadastro"), DADOS_CADASTRO)
        link = re.search(r"http://testserver(\S+)", mail.outbox[0].body).group(1)
        link_errado = link.rsplit("/", 2)[0] + "/token-errado/"
        resposta = self.client.get(link_errado, follow=True)
        self.assertContains(resposta, "Link de confirmação inválido ou expirado")
        self.assertFalse(User.objects.get(email="maria@exemplo.com").is_active)


class LoginTest(TestCase):
    """UC02 / RF003."""

    def setUp(self):
        self.user = User.objects.create_user(username="joao@exemplo.com", email="joao@exemplo.com", password="TreinoForte2026")

    def test_login_com_email_vai_para_o_perfil(self):
        resposta = self.client.post(reverse("login"), {"username": "joao@exemplo.com", "password": "TreinoForte2026"})
        self.assertRedirects(resposta, reverse("contas:perfil"))

    def test_senha_errada_mostra_erro(self):
        resposta = self.client.post(reverse("login"), {"username": "joao@exemplo.com", "password": "errada"})
        self.assertContains(resposta, "E-mail ou senha incorretos.")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_conta_nao_confirmada_pede_confirmacao(self):
        # UC02, exceção 3b / RN002
        self.user.is_active = False
        self.user.save()
        resposta = self.client.post(reverse("login"), {"username": "joao@exemplo.com", "password": "TreinoForte2026"})
        self.assertContains(resposta, "Confirme seu e-mail antes de entrar.")
        self.assertNotIn("_auth_user_id", self.client.session)


class PermissoesTest(TestCase):
    """Rotas protegidas por login e por tipo de conta (RN007 / RN008)."""

    def test_rotas_internas_mandam_para_o_login(self):
        for nome in ["contas:perfil", "metricas:evolucao", "planos:treinos", "planos:validacoes"]:
            rota = reverse(nome)
            self.assertRedirects(self.client.get(rota), f"{reverse('login')}?next={rota}")

    def test_aluno_nao_abre_rotas_do_especialista(self):
        self.client.force_login(criar_usuario("aluno@exemplo.com"))
        resposta = self.client.get(reverse("planos:validacoes"), follow=True)
        self.assertRedirects(resposta, reverse("contas:home"))
        self.assertContains(resposta, "Esta área é exclusiva para especialistas.")


@override_settings(MEDIA_ROOT=MEDIA_TESTE)
class PerfilTest(TestCase):
    """UC04 / RF004 / RN001 / RN008."""

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA_TESTE, ignore_errors=True)

    def setUp(self):
        self.user = criar_usuario("maria@exemplo.com")
        self.client.force_login(self.user)

    def test_editar_salva_os_dados(self):
        resposta = self.client.post(reverse("contas:perfil_editar"), dados_perfil())
        self.assertRedirects(resposta, reverse("contas:perfil"))
        self.user.refresh_from_db()
        self.assertEqual(self.user.username, "maria")
        self.assertEqual(self.user.perfil.nome_completo, "Maria Souza")

    def test_username_repetido_mostra_erro_e_nao_salva_nada(self):
        User.objects.create_user(username="joao", password="TreinoForte2026")
        resposta = self.client.post(reverse("contas:perfil_editar"), dados_perfil(username="joao"))
        self.assertTrue(resposta.context["usuario_form"].has_error("username"))
        self.user.perfil.refresh_from_db()
        self.assertEqual(self.user.perfil.nome_completo, "Maria")  # o perfil também não foi salvo

    def test_perfil_privado_de_outra_pessoa_da_404(self):
        privado = criar_usuario("privado@exemplo.com")
        resposta = self.client.get(reverse("contas:perfil_publico", args=[privado.id]))
        self.assertEqual(resposta.status_code, 404)


@override_settings(MEDIA_ROOT=MEDIA_TESTE)
class VerificacaoTest(TestCase):
    """UC05 / UC11 / RF008 / RN007."""

    def setUp(self):
        self.user = criar_usuario("nutri@exemplo.com", "Especialista")
        self.client.force_login(self.user)

    def test_enviar_pdf_cria_pedido_pendente(self):
        dados = {"area_atuacao": "Nutricionista", "registro_profissional": "CRN-12345", "documento": pdf()}
        resposta = self.client.post(reverse("contas:verificacao"), dados)
        self.assertRedirects(resposta, reverse("contas:verificacao"))
        self.assertEqual(Especialista.objects.get(user=self.user).status_verificacao, "Pendente")

    def test_formato_invalido_e_recusado(self):
        exe = SimpleUploadedFile("virus.exe", b"MZ...", content_type="application/octet-stream")
        dados = {"area_atuacao": "Nutricionista", "registro_profissional": "CRN-12345", "documento": exe}
        resposta = self.client.post(reverse("contas:verificacao"), dados)
        self.assertTrue(resposta.context["form"].has_error("documento"))
        self.assertFalse(Especialista.objects.exists())

    def test_admin_verifica_e_especialista_recebe_email(self):
        especialista = Especialista.objects.create(
            user=self.user, area_atuacao="Nutricionista", registro_profissional="CRN-1", documento=pdf(),
        )
        self.client.force_login(User.objects.create_superuser(username="admin", password="TreinoForte2026"))
        # troca o status direto na lista do admin (list_editable)
        self.client.post(reverse("admin:contas_especialista_changelist"), {
            "form-TOTAL_FORMS": "1", "form-INITIAL_FORMS": "1",
            "form-0-id": str(especialista.id), "form-0-status_verificacao": "Verificado", "_save": "Salvar",
        })
        especialista.refresh_from_db()
        self.assertEqual(especialista.status_verificacao, "Verificado")
        self.assertEqual(mail.outbox[0].to, ["nutri@exemplo.com"])
        self.assertIn("VERIFICADO", mail.outbox[0].body)


class ValorLimiteContasTest(TestCase):
    """Análise de valor limite (PDS, seção 12.4): logo abaixo, no limite e logo acima.
    Testa os formulários direto, sem navegador (teste de unidade)."""

    def setUp(self):
        self.user = criar_usuario("maria@exemplo.com")

    def test_senha_com_no_minimo_8_caracteres(self):
        for senha, deve_aceitar in [("Qz7#vLp", False), ("Qz7#vLp2", True), ("Qz7#vLp2k", True)]:
            with self.subTest(tamanho=len(senha)):
                form = CadastroForm({**DADOS_CADASTRO, "email": "ana@exemplo.com", "password1": senha, "password2": senha})
                self.assertEqual(form.is_valid(), deve_aceitar)

    def test_descricao_com_no_maximo_150_caracteres(self):
        for tamanho, deve_aceitar in [(149, True), (150, True), (151, False)]:
            with self.subTest(tamanho=tamanho):
                form = PerfilForm(dados_perfil(descricao="x" * tamanho), instance=self.user.perfil)
                self.assertEqual(form.is_valid(), deve_aceitar)

    def test_foto_com_no_maximo_2_mb(self):
        for tamanho, deve_aceitar in [
            (TAMANHO_MAXIMO_FOTO - 1, True), (TAMANHO_MAXIMO_FOTO, True), (TAMANHO_MAXIMO_FOTO + 1, False),
        ]:
            with self.subTest(bytes=tamanho):
                foto = imagem_png()
                foto.size = tamanho  # "finge" o tamanho do arquivo
                form = PerfilForm(dados_perfil(), {"foto": foto}, instance=self.user.perfil)
                self.assertEqual(form.is_valid(), deve_aceitar)

    def test_documento_com_no_maximo_5_mb(self):
        for tamanho, deve_aceitar in [
            (TAMANHO_MAXIMO_DOCUMENTO - 1, True), (TAMANHO_MAXIMO_DOCUMENTO, True), (TAMANHO_MAXIMO_DOCUMENTO + 1, False),
        ]:
            with self.subTest(bytes=tamanho):
                documento = pdf()
                documento.size = tamanho
                form = EspecialistaForm({"area_atuacao": "Nutricionista", "registro_profissional": "CRN-9"}, {"documento": documento})
                self.assertEqual(form.is_valid(), deve_aceitar)
