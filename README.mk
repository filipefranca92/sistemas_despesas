# Sistema de Gestão Financeira Pessoal

Sistema web desenvolvido em Python/Django para gerenciamento de despesas e rendas pessoais, permitindo o controle financeiro através de uma interface web e de uma API REST.

---

# Sobre o Projeto

O Sistema de Gestão Financeira Pessoal foi desenvolvido com o objetivo de auxiliar usuários no acompanhamento de receitas e despesas, proporcionando organização financeira, consulta de históricos e categorização dos registros.

A aplicação possui autenticação de usuários, controle de acesso individual aos dados e API REST para integração com aplicações externas.

---

# Principais Funcionalidades

## Autenticação de Usuários

- Cadastro de novos usuários.
- Login utilizando autenticação nativa do Django.
- Login automático após o registro.
- Controle de acesso por usuário.

---

## Gestão de Despesas

Permite:

- Cadastrar despesas.
- Editar despesas.
- Excluir despesas.
- Consultar histórico de despesas.
- Filtrar por mês e ano.
- Visualizar total de gastos do período.

### Informações registradas

- Valor
- Descrição
- Categoria
- Forma de pagamento
- Data de cadastro
- Usuário responsável

---

## Gestão de Rendas

Permite:

- Registrar receitas financeiras.
- Consultar rendas por usuário.
- Disponibilização via API REST.

---

## Categorias

As despesas podem ser classificadas por categorias.

Exemplos:

- Alimentação
- Transporte
- Moradia
- Lazer
- Educação
- Outros

---

## Formas de Pagamento

As despesas podem ser associadas a:

- Dinheiro
- PIX
- Cartão de Crédito
- Cartão de Débito
- Transferência Bancária

---

## Histórico Financeiro

Recursos disponíveis:

- Consulta por período.
- Ordenação por data.
- Paginação dos resultados.
- Cálculo automático dos gastos mensais.

---

## API REST

A aplicação disponibiliza endpoints REST para integração com outros sistemas.

### Recursos disponíveis

- Categorias
- Formas de Pagamento
- Despesas
- Rendas

### Operações suportadas

- GET
- POST
- PUT
- PATCH
- DELETE

---

# Tecnologias Utilizadas

## Backend

- Python 3
- Django 6
- Django REST Framework

## Banco de Dados

- MySQL
- PostgreSQL (compatível)

## Frontend

- HTML5
- CSS3
- Django Templates

## Servidor

- Gunicorn
- WhiteNoise

---

# Estrutura do Projeto

```text
sistemas_despesas/
│
├── manage.py
├── requirements.txt
├── Procfile
│
├── projeto_despesas/
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
│
├── despesas/
│   ├── admin.py
│   ├── models.py
│   ├── views.py
│   ├── serializers.py
│   ├── urls.py
│   ├── tests.py
│   └── migrations/
│
└── templates/
```

---

# Modelo de Dados

## Categoria

Representa a classificação da despesa.

| Campo | Tipo |
|---------|---------|
| id | Auto Increment |
| nome | CharField |

---

## FormaDePagamento

Representa o método utilizado para pagamento.

| Campo | Tipo |
|---------|---------|
| id | Auto Increment |
| nome | CharField |

---

## Despesa

Registro principal de gastos.

| Campo | Tipo |
|---------|---------|
| id | Auto Increment |
| valor | DecimalField |
| descricao | TextField |
| data | DateField |
| categoria | ForeignKey |
| forma_pagamento | ForeignKey |
| usuario | ForeignKey(User) |

---

## Renda

Registro de receitas financeiras.

| Campo | Tipo |
|---------|---------|
| id | Auto Increment |
| valor | DecimalField |
| descricao | CharField |
| data | DateField |
| usuario | ForeignKey(User) |

---

# Relacionamentos

```text
Usuário
│
├── Renda
│
└── Despesa
      │
      ├── Categoria
      └── Forma de Pagamento
```

---

# Segurança

## Autenticação

Utiliza o sistema nativo do Django.

Recursos:

- Login obrigatório para acesso ao sistema.
- Sessões autenticadas.
- Controle de permissões.

---

## Isolamento de Dados

Cada usuário visualiza apenas seus próprios registros.

Exemplo:

```python
Despesa.objects.filter(usuario=request.user)
```

---

## Proteção de Registros

Durante edição ou exclusão:

```python
get_object_or_404(
    Despesa,
    id=id,
    usuario=request.user
)
```

Impede acesso a registros de outros usuários.

---

## Transações Atômicas

Operações críticas utilizam:

```python
transaction.atomic()
```

Garantindo integridade dos dados.

---

# Performance

## Paginação

Listagem de despesas dividida em páginas com 5 registros.

---

## Cache

A API de despesas utiliza cache por 5 minutos.

```python
cache_page(60 * 5)
```

---

## Indexação

O campo de data possui índice para otimizar consultas por período.

---

# Instalação

## Clonar o Repositório

```bash
git clone <repositorio>
```

## Acessar a Pasta

```bash
cd sistemas_despesas
```

## Criar Ambiente Virtual

```bash
python -m venv venv
```

## Ativar Ambiente Virtual

### Windows

```bash
venv\Scripts\activate
```

### Linux/Mac

```bash
source venv/bin/activate
```

---

## Instalar Dependências

```bash
pip install -r requirements.txt
```

---

# Executar Migrações

```bash
python manage.py makemigrations
python manage.py migrate
```

---

# Criar Usuário Administrador

```bash
python manage.py createsuperuser
```

---

# Executar Aplicação

```bash
python manage.py runserver
```

Acesse:

```text
http://127.0.0.1:8000
```

---

# Rotas da Aplicação

## Interface Web

| URL | Descrição |
|-------|------------|
| / | Página inicial |
| /historico/ | Histórico de despesas |
| /adicionar/ | Cadastro de despesas |
| /editar/<id>/ | Edição |
| /excluir/<id>/ | Exclusão |

---

## API REST

| Endpoint |
|------------|
| /api/categorias/ |
| /api/formas-pagamento/ |
| /api/despesas/ |
| /api/rendas/ |

---

# Painel Administrativo

O sistema utiliza o Django Admin para gerenciamento dos dados.

Através do painel administrativo é possível:

- Gerenciar usuários.
- Gerenciar categorias.
- Gerenciar formas de pagamento.
- Gerenciar despesas.
- Gerenciar rendas.

Acesso padrão:

```text
/admin/
```

---

# Possíveis Evoluções

- Dashboard com gráficos financeiros.
- Relatórios em PDF.
- Exportação para Excel.
- Metas financeiras.
- Controle de orçamento mensal.
- Notificações de vencimento.
- Aplicativo mobile.

---

# Licença

Projeto desenvolvido para fins acadêmicos e de aprendizagem, podendo ser expandido para utilização em ambientes corporativos mediante adequações de segurança e infraestrutura.