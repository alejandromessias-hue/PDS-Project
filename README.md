# ProgressoFit

Sistema web para acompanhamento da evolução física de praticantes de musculação,
com registro de métricas corporais, fichas de treino e planos alimentares revisados por
profissionais habilitados.

> **Status:** Etapa 2 (entrega final) concluída: autenticação real, rotas protegidas por tipo de usuário,
> CRUD completo com persistência no banco, regras de negócio no backend e testes automatizados.

## Equipe
- Alejandro (alejandro.messias@escolar.ifrn.edu.br)
- Erick (douglas.erick@escolar.ifrn.edu.br)
- Alan (lima.alan@escolar.ifrn.edu.br)

## Tecnologias
- **Backend:** Python 3.12 ou mais novo, Django 6.1 (padrão MVT, views baseadas em funções e `ModelForm`)
- **Banco de dados:** SQLite (via Django ORM)
- **Upload de imagens:** Pillow (foto de perfil)
- **Frontend:** HTML5, CSS3, JavaScript, Bootstrap 5, Bootstrap Icons e Chart.js
- **Versionamento e gestão:** Git, GitHub e GitHub Projects

---

## Como executar

**Pré-requisito:** ter o [Python](https://www.python.org/downloads/) **3.12 ou mais novo** instalado
(o Django 6.1 não instala em versões anteriores). Confira com `python --version`.
Se tiver mais de uma versão no Windows, crie o ambiente virtual com `py -3.13 -m venv venv`.

1. Clone o repositório:
   ```bash
   git clone https://github.com/Ale-Erick/progresso-fit.git
   cd progresso-fit
   ```

2. Crie e ative o ambiente virtual:
   ```bash
   python -m venv venv
   ```
   - Windows: `.\venv\Scripts\activate`
   - Linux ou macOS: `source venv/bin/activate`

3. Instale as dependências (com o ambiente virtual ativado):
   ```bash
   pip install -r requirements.txt
   ```

4. Crie o banco de dados aplicando as migrações:
   ```bash
   python manage.py migrate
   ```

5. **Popule o banco com os dados de demonstração** (contas, medições, treinos e planos):
   ```bash
   python manage.py popular_banco
   ```
   Pode rodar o comando mais de uma vez: ele não duplica os dados.

6. Crie um usuário administrador (para verificar especialistas no `/admin`):
   ```bash
   python manage.py createsuperuser
   ```

7. Rode o servidor:
   ```bash
   python manage.py runserver
   ```
   Acesse <http://127.0.0.1:8000>. Sem login, o sistema abre a tela de **Entrar**.

### Contas de demonstração
Criadas pelo `popular_banco`. **Senha de todas: `ProgressoFit2026`** (só para testes).

| Conta | Tipo | O que dá para ver |
|---|---|---|
| `aluno@progressofit.com` | Aluno | 6 medições no gráfico (com o nível de cada dia), 2 treinos e planos em todos os status |
| `nutri@progressofit.com` | Especialista **verificada** | Painel de validações com um plano pendente para revisar |
| `educador@progressofit.com` | Especialista **pendente** | Painel bloqueado até o administrador verificar (RN007) |

### E-mails (confirmação de conta, recuperação de senha e resultado da verificação)
Em desenvolvimento, os e-mails **não são enviados de verdade**: eles aparecem **no terminal onde o
`runserver` está rodando** (backend de console do Django). Para ativar uma conta nova ou trocar a senha,
copie o link do terminal e abra no navegador. Quando o administrador verifica ou rejeita um especialista,
o e-mail de aviso ao especialista também aparece no terminal.

> **Dica para testar duas contas ao mesmo tempo** (por exemplo, o admin e um especialista): use uma
> **janela anônima** para a segunda conta. O navegador guarda uma sessão por site; entrar com outra conta
> na mesma janela troca a sessão, e um formulário aberto antes passa a ser recusado por segurança (CSRF).

### Variáveis de ambiente (opcional)
O projeto roda sem configurar nada. Para produção, as credenciais vêm de variáveis de ambiente (RNF004):

| Variável | Padrão | Para que serve |
|---|---|---|
| `DJANGO_SECRET_KEY` | chave de desenvolvimento | Chave secreta do Django |
| `DJANGO_DEBUG` | `True` | Com `False`, aparecem as páginas de erro do tema (404 e 500) |

Para ver as páginas de erro no navegador (PowerShell):
```powershell
$env:DJANGO_DEBUG="False"; python manage.py runserver --insecure
```
(O `--insecure` faz o `runserver` continuar entregando o CSS com o `DEBUG` desligado.)

### Rodando os testes
```bash
python manage.py test
```
São 41 testes automatizados, um arquivo `tests.py` por app, com o test client do Django: cadastro e
confirmação de e-mail, login, rotas protegidas por tipo de usuário, perfil, verificação do especialista,
medições, treinos, plano alimentar e os testes de valor limite das regras com números (seção 12.4 do PDS).

---

## Perfis e permissões

O tipo de conta (Aluno ou Especialista) é escolhido no cadastro. Cada perfil vê só o que está no
diagrama de casos de uso do [PDS](docs/PDS-ProgressoFit.pdf).

| Perfil | O que acessa | O que não vê |
|---|---|---|
| **Visitante** | Entrar, Criar conta, Confirmar e-mail, Recuperar senha | Todo o resto (qualquer endereço leva ao login) |
| **Aluno** | Início, Evolução (registrar, histórico, detalhe), Treinos (inclusive o treino sugerido), Nutrição, Perfil, Alterar senha | Verificação e painel do especialista |
| **Especialista** | Início, Verificação, Painel de validações (só se **verificado**), perfil dos alunos que ele revisa, Perfil, Alterar senha | Métricas, treinos e nutrição dos alunos |
| **Administrador** | `/admin`: verifica ou rejeita especialistas, com link para o documento enviado | — |

Se alguém tenta abrir uma tela de outro perfil, volta para o Início com um aviso (sem tela de erro).
Um objeto de outro usuário (medição, treino, plano) responde **404**. O perfil de outra pessoa só abre se
ela marcou "perfil público" ou para o especialista verificado que revisa um plano dela (RN008).

---

## O que foi entregue

### Etapa 1 (entrega parcial)
| Item | Entrega |
|---|---|
| 01. Repositório | Branches `main`, `develop` e `feature/*` |
| 02. Board | Quadro Kanban no [GitHub Projects](https://github.com/orgs/Ale-Erick/projects/3) |
| 03. Tema e protótipos | [`docs/tema.md`](docs/tema.md) e [PDS](docs/PDS-ProgressoFit.pdf) com regras de negócio, requisitos e casos de uso |
| 04. Telas com navegação | Todas as telas em HTML/CSS/JS no tema escuro dos protótipos |
| 05. Modelos de dados | Models, migrações, banco SQLite e Django Admin |

### Etapa 2 (entrega final)
| Item | Entrega |
|---|---|
| 06. Lógica de negócio nas views | Formulários do Django (`ModelForm` e `Form`) com validações no backend; regras RN001 a RN008 aplicadas nas views e nos forms |
| 07. CRUD e persistência | Perfil (criar, ver, editar com foto, excluir conta), medições (criar, ver, excluir), treinos (CRUD completo), verificação com upload de documento, pedido, cancelamento e revisão de planos; gravações com `transaction.atomic` quando mexem em mais de uma tabela |
| 08. Testes, refatoração e usabilidade | Testes automatizados de todos os fluxos, páginas de erro no tema (404, 403 de CSRF e 500), mensagens de sucesso e erro em toda operação, paginação e filtros |
| 09. Documentação e board | Este README e o board com todas as tarefas concluídas |

### Reta final (dezembro)
Com a entrada do Alan na equipe, foram feitos os itens do PDS que ainda faltavam e ajustes de usabilidade:

| Issue | Entrega | Base no PDS |
|---|---|---|
| #62 | Botão "olhinho" para mostrar ou esconder a senha | Usabilidade do UC01 e do UC02 |
| #63 | Alterar senha do usuário logado | RF003, RNF001 |
| #64 | Nível de conhecimento associado a cada medição | RF007, UC07 |
| #65 | Treino sugerido conforme o nível e as métricas | RF009, RN005, UC08 |
| #66 | E-mail ao especialista quando a verificação é decidida | UC11 (passo 5) |
| #67 | Perfil público e acesso do especialista revisor ao perfil do aluno | RN008 |
| #68 | Revisão final: responsividade, acessibilidade e documentação | RNF003, RNF006 |

### Funcionalidades
- **Autenticação:** cadastro com confirmação de e-mail (a conta só é ativada pelo link), login com **e-mail e senha**, logout, reenvio do link, recuperação de senha e alteração de senha com as views do `django.contrib.auth`; botão "olhinho" para mostrar a senha digitada.
- **Perfil:** foto, nome de usuário, nome completo, descrição, nível de conhecimento corporal e visibilidade; exclusão da conta. Um perfil marcado como público pode ser visto por outros usuários (só foto, nome, nível e descrição).
- **Métricas:** registro de medição (já vem com a última medição preenchida e com o nível de conhecimento do dia), evolução com indicadores, gráfico (Chart.js) e histórico paginado, detalhe com circunferências e exclusão.
- **Treinos:** fichas com exercícios, séries e repetições (criar, editar e excluir) e treino sugerido gerado pelo nível e pelas métricas mais recentes.
- **Nutrição:** o aluno pede um plano a um especialista verificado; o plano fica pendente e só aparece depois de aprovado ou ajustado, com a observação do especialista; o aluno pode cancelar o pedido.
- **Especialista:** envio do registro profissional e do documento (PDF ou imagem), aviso por e-mail quando o administrador decide a verificação, painel para aprovar, ajustar ou rejeitar os planos enviados para ele e acesso ao perfil dos alunos que ele revisa.

---

## Regras de negócio

| Regra | Onde é garantida |
|---|---|
| **RN001** E-mail e usuário únicos | `CadastroForm.clean_email` e o `unique` do `username` no `UsuarioForm` |
| **RN002** Conta só entra depois de confirmar o e-mail | Conta criada com `is_active=False`; link de uso único com `default_token_generator` (expira em 3 dias) |
| **RN003** Peso e altura obrigatórios | Campos obrigatórios no model, validados pelo `MetricaForm` |
| **RN004** Medição imutável | Não existe edição de medição (só registrar e excluir uma lançada por engano) |
| **RN005** Treino adequado ao nível | O treino sugerido é escolhido pelo nível do perfil (`SUGESTOES_POR_NIVEL`); o nível também aparece no treino e na revisão do plano |
| **RN006** Plano só aparece depois de aprovado | Plano nasce `Pendente`; a tela de nutrição só mostra o conteúdo de planos `Aprovado` ou `Ajustado` |
| **RN007** Só especialista verificado revisa | Decorator `@especialista_verificado_required` e `SolicitarPlanoForm` com especialistas verificados |
| **RN008** Cada aluno só vê os próprios dados | Consultas com `filter(user=request.user)` e `get_object_or_404(..., user=request.user)`; o perfil de terceiros só abre se for público ou para o especialista revisor (`perfil_publico_view`) |

---

## Telas e rotas

| Tela | Rota | Quem acessa |
|---|---|---|
| Início | `/` | Logado (conteúdo diferente para aluno e especialista) |
| Entrar | `/accounts/login/` | Visitante |
| Sair | `/accounts/logout/` (POST, botão no header) | Logado |
| Criar conta | `/cadastro/` | Visitante |
| Confirme seu e-mail / reenviar link | `/cadastro/confirme-email/` | Visitante |
| Ativar conta (link do e-mail) | `/ativar/<uid>/<token>/` | Visitante |
| Recuperar senha | `/accounts/password_reset/` | Visitante |
| Criar nova senha (link do e-mail) | `/senha/<uid>/<token>/` | Visitante |
| Perfil / Editar / Excluir conta | `/perfil/`, `/perfil/editar/`, `/perfil/excluir/` | Logado |
| Alterar senha | `/accounts/password_change/` | Logado |
| Perfil de outro usuário | `/usuarios/<id>/` | Logado (só perfil público ou especialista revisor) |
| Verificação profissional | `/especialista/verificacao/` | Especialista |
| Registrar medição | `/metricas/registrar/` | Aluno |
| Evolução corporal | `/metricas/evolucao/` | Aluno |
| Detalhe / excluir medição | `/metricas/detalhe/<id>/`, `/metricas/detalhe/<id>/excluir/` | Aluno |
| Treinos (listar, novo, editar, excluir) | `/planos/treinos/`, `/planos/treinos/novo/`, `/planos/treinos/<id>/editar/`, `/planos/treinos/<id>/excluir/` | Aluno |
| Gerar treino sugerido | `/planos/treinos/gerar/` (POST) | Aluno |
| Nutrição / pedir plano / cancelar | `/planos/nutricao/`, `/planos/nutricao/solicitar/`, `/planos/nutricao/<id>/cancelar/` | Aluno |
| Painel de validações | `/planos/validacoes/?status=Pendente` | Especialista verificado |
| Revisão do plano | `/planos/validacoes/<id>/` | Especialista verificado (só os planos dele) |
| Administração | `/admin/` | Administrador |

As rotas de criar, editar e excluir só gravam com **POST** (as exclusões abrem um modal de confirmação).
Os links de e-mail usam rotas curtas para caber em uma linha do e-mail e não quebrar no terminal.

---

## Modelos de dados

| App | Model | Descrição |
|---|---|---|
| `contas` | `Perfil` | Ligado ao `User` (criado automaticamente por um *signal*): tipo de conta, foto, nome completo, descrição, visibilidade e nível de conhecimento corporal |
| `contas` | `Especialista` | Área de atuação, registro profissional (único), documento comprobatório (PDF, JPG ou PNG) e status de verificação (Pendente, Verificado ou Rejeitado) |
| `metricas` | `MetricaCorporal` | Data, peso e altura (obrigatórios), % de gordura, gordura visceral, metabolismo basal, 10 circunferências e o nível de conhecimento do dia |
| `planos` | `Treino` | Ficha de treino do aluno; cada linha da descrição vira um exercício ("Supino reto 4x10") |
| `planos` | `PlanoAlimentar` | Plano do aluno, especialista revisor, status (Pendente, Aprovado, Ajustado ou Rejeitado), observação e data da revisão |

---

## Decisões técnicas
- **Views baseadas em funções e formulários do Django**, no mesmo padrão das aulas: `if request.method == "POST"`, `form.is_valid()`, `form.save()`, `messages` e `redirect`.
- **Login por e-mail:** um backend simples (`contas/backends.py`) procura o usuário pelo e-mail. O `/admin` continua entrando com o nome de usuário.
- **Permissões por tipo de conta:** decorators em `contas/permissoes.py` (`@aluno_required`, `@especialista_required` e `@especialista_verificado_required`), que funcionam como o `@login_required` e também conferem o tipo.
- **Uploads** ficam em `media/` (fora do Git, pelo `.gitignore`).

### Fora do escopo desta entrega
- Login com Google (OAuth).
- Integração real com IA: a proposta de plano alimentar e o treino sugerido são montados pelo próprio sistema a partir do nível e das métricas do aluno (e o plano ainda passa pela revisão do especialista).
- Envio real de e-mail por SMTP (em desenvolvimento os e-mails aparecem no terminal).
- Deploy em produção.

---

## Organização do repositório
- **Branches:** `main` (estável) ← `develop` (integração) ← `feature/<nome>`
- **Fluxo:** cada tarefa do board vira uma branch `feature/*` e um PR para a `develop`, aberto por um aluno e revisado pelo outro; a `main` recebe a `develop` no fim de cada etapa.
- **Commits:** padrão `tipo: descrição` (`feat`, `fix`, `docs`, `style`, `chore`, `test`, `refactor`)
- **Board:** [ProgressoFit - Board](https://github.com/orgs/Ale-Erick/projects/3)

## Estrutura
```
progresso-fit/
├── core/          # configurações (settings) e rotas principais
├── contas/        # Perfil, Especialista, cadastro, login por e-mail, perfil, verificação e permissões
├── metricas/      # MetricaCorporal: registrar, evolução e detalhe
├── planos/        # Treino e PlanoAlimentar: treinos, nutrição, painel e revisão
│   └── management/commands/popular_banco.py   # dados de demonstração
├── templates/     # base.html, includes/, registration/ (login e senha) e páginas de erro
├── static/        # css/style.css e js/main.js
├── docs/          # tema, protótipos e PDS (requisitos e casos de uso)
└── manage.py
```

> Se o visual não atualizar depois de uma mudança no CSS, recarregue a página com **Ctrl + F5**.
