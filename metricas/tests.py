from datetime import date, timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .forms import MetricaForm
from .models import MetricaCorporal


def criar_medicao(user, data, peso="80.00", altura="1.75"):
    return MetricaCorporal.objects.create(user=user, data=data, peso=peso, altura=altura)


class MetricasTest(TestCase):
    """UC03 / UC06 / UC07 / RF005 a RF007 / RN003 / RN004 / RN008."""

    def setUp(self):
        self.aluno = User.objects.create_user(username="aluno@exemplo.com", email="aluno@exemplo.com", password="TreinoForte2026")
        self.outro = User.objects.create_user(username="outro@exemplo.com", email="outro@exemplo.com", password="TreinoForte2026")
        self.client.force_login(self.aluno)

    def test_post_valido_salva_para_o_usuario_logado(self):
        resposta = self.client.post(reverse("metricas:registrar"), {
            "data": timezone.localdate().isoformat(), "peso": "72.5", "altura": "1.80",
            "percentual_gordura": "16.3", "nivel_conhecimento": "Iniciante",
        })
        self.assertRedirects(resposta, reverse("metricas:evolucao"))
        self.assertEqual(MetricaCorporal.objects.get().user, self.aluno)

    def test_sem_peso_e_altura_mostra_erro(self):
        # RN003: peso e altura são obrigatórios
        resposta = self.client.post(reverse("metricas:registrar"), {"data": timezone.localdate().isoformat()})
        self.assertTrue(resposta.context["form"].has_error("peso"))
        self.assertTrue(resposta.context["form"].has_error("altura"))
        self.assertFalse(MetricaCorporal.objects.exists())

    def test_nivel_da_medicao_atualiza_o_perfil(self):
        # RF007: o nível fica na medição e passa a ser o nível do perfil
        self.client.post(reverse("metricas:registrar"), {
            "data": timezone.localdate().isoformat(), "peso": "70", "altura": "1.70", "nivel_conhecimento": "Avançado",
        })
        self.assertEqual(MetricaCorporal.objects.get().nivel_conhecimento, "Avançado")
        self.aluno.perfil.refresh_from_db()
        self.assertEqual(self.aluno.perfil.nivel_conhecimento, "Avançado")

    def test_evolucao_mostra_so_as_medicoes_do_aluno(self):
        # RN008
        criar_medicao(self.aluno, date(2026, 11, 1), peso="81.00")
        criar_medicao(self.outro, date(2026, 11, 2), peso="99.00")
        resposta = self.client.get(reverse("metricas:evolucao"))
        self.assertNotContains(resposta, "99,00")
        self.assertEqual(len(resposta.context["page_obj"]), 1)

    def test_detalhe_de_outro_aluno_da_404(self):
        # RN008
        metrica = criar_medicao(self.outro, date(2026, 11, 1))
        self.assertEqual(self.client.get(reverse("metricas:detalhe", args=[metrica.id])).status_code, 404)

    def test_excluir_por_get_nao_apaga(self):
        # RN004: o histórico só muda por uma exclusão confirmada (POST)
        metrica = criar_medicao(self.aluno, date(2026, 11, 1))
        self.assertEqual(self.client.get(reverse("metricas:excluir", args=[metrica.id])).status_code, 405)
        self.assertTrue(MetricaCorporal.objects.exists())


class ValorLimiteMedicaoTest(TestCase):
    """Análise de valor limite (PDS, seção 12.4): logo abaixo, no limite e logo acima.
    Testa o MetricaForm direto, sem navegador (teste de unidade)."""

    def conferir(self, campo, casos):
        for valor, deve_aceitar in casos:
            # subTest: se um valor falhar, o Django mostra qual foi
            with self.subTest(campo=campo, valor=valor):
                dados = {"data": timezone.localdate().isoformat(), "peso": "70.00", "altura": "1.70", "nivel_conhecimento": "Iniciante"}
                dados[campo] = valor
                self.assertEqual(MetricaForm(dados).is_valid(), deve_aceitar)

    def test_peso_entre_1_e_999(self):
        self.conferir("peso", [
            ("0.99", False), ("1.00", True), ("1.01", True),
            ("998.99", True), ("999.00", True), ("999.01", False),
        ])

    def test_altura_entre_0_50_e_2_99(self):
        self.conferir("altura", [
            ("0.49", False), ("0.50", True), ("0.51", True),
            ("2.98", True), ("2.99", True), ("3.00", False),
        ])

    def test_percentual_de_gordura_entre_0_e_100(self):
        # campo opcional: vazio é aceito
        self.conferir("percentual_gordura", [
            ("-0.1", False), ("0.0", True), ("0.1", True),
            ("99.9", True), ("100.0", True), ("100.1", False),
            ("", True),
        ])

    def test_circunferencia_entre_0_e_300(self):
        self.conferir("cintura", [
            ("-1", False), ("0", True), ("1", True),
            ("299", True), ("300", True), ("301", False),
        ])

    def test_data_ate_hoje(self):
        # RN004: a medição nunca fica no futuro
        hoje = timezone.localdate()
        self.conferir("data", [
            ((hoje - timedelta(days=1)).isoformat(), True),
            (hoje.isoformat(), True),
            ((hoje + timedelta(days=1)).isoformat(), False),
        ])
