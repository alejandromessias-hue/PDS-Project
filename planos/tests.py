from datetime import date

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from contas.models import Especialista
from metricas.models import MetricaCorporal

from .models import PlanoAlimentar, Treino
from .views import SUGESTOES_POR_NIVEL


def criar_usuario(email, tipo="Aluno"):
    user = User.objects.create_user(username=email, email=email, password="TreinoForte2026")
    user.perfil.tipo = tipo
    user.perfil.nome_completo = email.split("@")[0].title()
    user.perfil.save()
    return user


def criar_especialista(email, status="Verificado", registro="CRN-1"):
    user = criar_usuario(email, "Especialista")
    especialista = Especialista.objects.create(
        user=user, area_atuacao="Nutricionista", registro_profissional=registro, status_verificacao=status,
    )
    return user, especialista


def medir(user, gordura=None):
    MetricaCorporal.objects.create(user=user, data=date(2026, 12, 1), peso=75, altura=1.75, percentual_gordura=gordura)


class TreinoTest(TestCase):
    """CRUD de treinos e treino sugerido (UC08 / RF009 / RN005 / RN008)."""

    def setUp(self):
        self.aluno = criar_usuario("aluno@exemplo.com")
        self.client.force_login(self.aluno)

    def test_criar_sem_exercicios_mostra_erro(self):
        resposta = self.client.post(reverse("planos:treino_criar"), {"titulo": "Treino A", "descricao": "   \n  "})
        self.assertTrue(resposta.context["form"].has_error("descricao"))
        self.assertFalse(Treino.objects.exists())

    def test_nao_edita_treino_de_outro_aluno(self):
        # RN008
        treino = Treino.objects.create(user=criar_usuario("outro@exemplo.com"), titulo="Treino A", descricao="Supino 4x10")
        self.assertEqual(self.client.get(reverse("planos:treino_editar", args=[treino.id])).status_code, 404)

    def test_cada_nivel_recebe_a_sua_ficha(self):
        # RN005: o treino respeita o nível do perfil
        medir(self.aluno)
        for nivel in ["Iniciante", "Intermediário", "Avançado"]:
            self.aluno.perfil.nivel_conhecimento = nivel
            self.aluno.perfil.save()
            self.client.post(reverse("planos:gerar_treino"))
            treino = Treino.objects.filter(user=self.aluno).latest("id")
            self.assertEqual(treino.descricao.splitlines(), SUGESTOES_POR_NIVEL[nivel])

    def test_sem_medicao_nao_gera_treino(self):
        # UC08, exceção 2a
        resposta = self.client.post(reverse("planos:gerar_treino"))
        self.assertRedirects(resposta, reverse("metricas:registrar"))
        self.assertFalse(Treino.objects.exists())


class PlanoAlimentarTest(TestCase):
    """UC09 / UC10 / RF010 / RN006 / RN007."""

    def setUp(self):
        self.aluno = criar_usuario("aluno@exemplo.com")
        self.nutri, self.verificado = criar_especialista("nutri@exemplo.com")
        _, self.nao_verificado = criar_especialista("pendente@exemplo.com", status="Pendente", registro="CRN-2")
        self.client.force_login(self.aluno)

    def pedir_plano(self, especialista):
        dados = {"objetivo": "Emagrecimento", "especialista": especialista.id, "refeicoes": "5", "restricoes": ""}
        return self.client.post(reverse("planos:solicitar_plano"), dados, follow=True)

    def test_pedido_cria_plano_pendente_sem_mostrar_o_conteudo(self):
        medir(self.aluno)
        resposta = self.pedir_plano(self.verificado)
        plano = PlanoAlimentar.objects.get()
        self.assertEqual(plano.status, "Pendente")
        self.assertNotContains(resposta, "Objetivo: Emagrecimento")  # RN006

    def test_sem_medicao_nao_pode_pedir(self):
        resposta = self.pedir_plano(self.verificado)
        self.assertContains(resposta, "Registre uma medição corporal antes")
        self.assertFalse(PlanoAlimentar.objects.exists())

    def test_especialista_nao_verificado_e_recusado(self):
        # RN007: o formulário só aceita especialistas verificados
        medir(self.aluno)
        resposta = self.pedir_plano(self.nao_verificado)
        self.assertTrue(resposta.context["form"].has_error("especialista"))
        self.assertFalse(PlanoAlimentar.objects.exists())

    def test_especialista_pendente_nao_abre_o_painel(self):
        # RN007 / UC10, exceção 0a
        pendente = User.objects.get(username="pendente@exemplo.com")
        self.client.force_login(pendente)
        resposta = self.client.get(reverse("planos:validacoes"), follow=True)
        self.assertRedirects(resposta, reverse("contas:verificacao"))
        self.assertContains(resposta, "só é liberado depois que o administrador verificar")

    def test_aprovar_libera_o_plano_para_o_aluno(self):
        plano = PlanoAlimentar.objects.create(user=self.aluno, especialista=self.verificado, titulo="Plano", descricao="Sugestão do sistema")
        self.client.force_login(self.nutri)
        self.client.post(reverse("planos:revisar", args=[plano.id]), {"decisao": "Aprovado", "observacao": "Beba bastante água."})
        plano.refresh_from_db()
        self.assertEqual(plano.status, "Aprovado")
        # RN006: agora o aluno vê o conteúdo do plano
        self.client.force_login(self.aluno)
        self.assertContains(self.client.get(reverse("planos:nutricao")), "Sugestão do sistema")

    def test_ajustar_sem_texto_mostra_erro(self):
        plano = PlanoAlimentar.objects.create(user=self.aluno, especialista=self.verificado, titulo="Plano", descricao="Sugestão")
        self.client.force_login(self.nutri)
        resposta = self.client.post(reverse("planos:revisar", args=[plano.id]), {"decisao": "Ajustado", "descricao_ajustada": "   "})
        self.assertTrue(resposta.context["form"].has_error("descricao_ajustada"))
        plano.refresh_from_db()
        self.assertEqual(plano.status, "Pendente")


class ValorLimiteTreinoSugeridoTest(TestCase):
    """RN005 / RF009: com 25% de gordura ou mais, o treino sugerido ganha um aeróbico.
    Análise de valor limite (PDS, seção 12.4): 24,9 / 25,0 / 25,1."""

    def test_aerobico_a_partir_de_25_por_cento_de_gordura(self):
        aluno = criar_usuario("aluno@exemplo.com")
        self.client.force_login(aluno)
        for gordura, tem_aerobico in [("24.9", False), ("25.0", True), ("25.1", True)]:
            with self.subTest(gordura=gordura):
                MetricaCorporal.objects.all().delete()
                Treino.objects.all().delete()
                medir(aluno, gordura)
                self.client.post(reverse("planos:gerar_treino"))
                self.assertEqual("Bicicleta ergométrica 1x20" in Treino.objects.get().descricao, tem_aerobico)
