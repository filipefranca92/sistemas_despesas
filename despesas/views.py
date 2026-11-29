from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.http import HttpResponse
from .models import Despesa, Categoria, FormaDePagamento, Renda
from .categorizador import sugerir_categoria
from django.contrib.auth.models import User
from django.db.models import Sum
from django.core.paginator import Paginator
from django.db import transaction
from datetime import datetime, date
from decimal import Decimal, InvalidOperation
import csv
import io
import re
import openpyxl
from openpyxl.styles import Font, PatternFill

# IMPORTS DE AUTENTICAÇÃO
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login

# API REST E CACHE
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from .serializers import CategoriaSerializer, FormaDePagamentoSerializer, DespesaSerializer, RendaSerializer
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from django.views.decorators.vary import vary_on_cookie

# =====================================================================
# VIEWS DE AUTENTICAÇÃO (Login / Registo)
# =====================================================================

def registrar(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('home')
    else:
        form = UserCreationForm()
    return render(request, 'despesas/registrar.html', {'form': form})

# =====================================================================
# VIEWS DO FRONTEND (Protegidas com @login_required)
# =====================================================================

@login_required
def home(request):
    return render(request, 'despesas/home.html')

@login_required
def listar_despesas(request):
    mes_atual = request.GET.get('mes', datetime.now().month)
    ano_atual = request.GET.get('ano', datetime.now().year)
    usuario_atual = request.user

    query_base = Despesa.objects.filter(
        usuario=usuario_atual,
        data__month=mes_atual,
        data__year=ano_atual
    ).order_by('-data', '-id')
    
    total_mes = query_base.aggregate(Sum('valor'))['valor__sum'] or 0
    paginator = Paginator(query_base, 5)
    page_obj = paginator.get_page(request.GET.get('page'))

    context = {
        'despesas': page_obj,
        'total_mes': total_mes,
        'mes_selecionado': int(mes_atual),
        'ano_selecionado': int(ano_atual)
    }
    return render(request, 'despesas/listar.html', context)

@login_required
def adicionar_despesa(request):
    if request.method == 'POST':
        with transaction.atomic():
            Despesa.objects.create(
                valor=request.POST.get('valor'),
                descricao=request.POST.get('descricao'),
                categoria_id=request.POST.get('categoria'),
                forma_pagamento_id=request.POST.get('forma_pagamento'),
                usuario=request.user
            )
        return redirect('listar')
    
    context = {
        'categorias': Categoria.objects.all(),
        'formas_pagamento': FormaDePagamento.objects.all()
    }
    return render(request, 'despesas/adicionar.html', context)

@login_required
@transaction.atomic
def editar_despesa(request, id):
    despesa = get_object_or_404(Despesa, id=id, usuario=request.user)
    
    if request.method == 'POST':
        despesa.valor = request.POST.get('valor')
        despesa.descricao = request.POST.get('descricao')
        despesa.categoria_id = request.POST.get('categoria')
        despesa.forma_pagamento_id = request.POST.get('forma_pagamento')
        despesa.save()
        return redirect('listar')

    context = {
        'despesa': despesa,
        'categorias': Categoria.objects.all(),
        'formas_pagamento': FormaDePagamento.objects.all()
    }
    return render(request, 'despesas/editar.html', context)

@login_required
@transaction.atomic
def excluir_despesa(request, id):
    despesa = get_object_or_404(Despesa, id=id, usuario=request.user)
    despesa.delete()
    return redirect('listar')

# =====================================================================
# FUNÇÕES AUXILIARES DE IMPORTAÇÃO E EXPORTAÇÃO
# =====================================================================

def _converter_data(valor_bruto):
    if isinstance(valor_bruto, datetime):
        return valor_bruto.date()
    if isinstance(valor_bruto, date):
        return valor_bruto
    texto = str(valor_bruto or '').strip()
    for formato in ('%d/%m/%Y', '%Y-%m-%d', '%d-%m-%Y', '%Y/%m/%d'):
        try:
            return datetime.strptime(texto[:10], formato).date()
        except ValueError:
            continue
    return date.today()

def _converter_valor(valor_bruto):
    if isinstance(valor_bruto, (int, float, Decimal)):
        return abs(Decimal(str(valor_bruto))).quantize(Decimal('0.01'))
    texto = str(valor_bruto or '').replace('R$', '').replace(' ', '').strip()
    if not texto:
        return None
    if ',' in texto and '.' in texto:
        texto = texto.replace('.', '').replace(',', '.')
    elif ',' in texto:
        texto = texto.replace(',', '.')
    try:
        valor = abs(Decimal(texto)).quantize(Decimal('0.01'))
        return valor if valor > 0 else None
    except InvalidOperation:
        return None

def _extrair_linhas_arquivo(arquivo):
    nome = arquivo.name.lower()
    linhas_extraidas = []

    if nome.endswith('.xlsx'):
        wb = openpyxl.load_workbook(arquivo, data_only=True)
        ws = wb.active
        for idx, row in enumerate(ws.iter_rows(values_only=True)):
            if idx == 0 or not row or len(row) < 3:
                continue
            data_val = _converter_data(row[0])
            descricao = str(row[1] or '').strip()
            valor = _converter_valor(row[2])
            categoria_nome = str(row[3] or '').strip() if len(row) > 3 else ''
            pagamento_nome = str(row[4] or '').strip() if len(row) > 4 else ''
            if descricao and valor:
                linhas_extraidas.append((data_val, descricao, valor, categoria_nome, pagamento_nome))

    elif nome.endswith('.csv'):
        conteudo = arquivo.read().decode('utf-8-sig', errors='replace')
        delimitador = ';' if ';' in conteudo.splitlines()[0] else ','
        leitor = csv.reader(io.StringIO(conteudo), delimiter=delimitador)
        for idx, row in enumerate(leitor):
            if idx == 0 or len(row) < 3:
                continue
            data_val = _converter_data(row[0])
            descricao = str(row[1] or '').strip()
            valor = _converter_valor(row[2])
            categoria_nome = str(row[3] or '').strip() if len(row) > 3 else ''
            pagamento_nome = str(row[4] or '').strip() if len(row) > 4 else ''
            if descricao and valor:
                linhas_extraidas.append((data_val, descricao, valor, categoria_nome, pagamento_nome))

    elif nome.endswith('.ofx'):
        conteudo = arquivo.read().decode('latin-1', errors='replace')
        transacoes = re.findall(r'<STMTTRN>(.*?)</STMTTRN>', conteudo, flags=re.DOTALL | re.IGNORECASE)
        for bloco in transacoes:
            m_data = re.search(r'<DTPOSTED>(\d{8})', bloco, flags=re.IGNORECASE)
            m_valor = re.search(r'<TRNAMT>([-+]?\d+[.,]?\d*)', bloco, flags=re.IGNORECASE)
            m_memo = re.search(r'<MEMO>(.*?)(?:<|\r|\n)', bloco, flags=re.IGNORECASE)
            m_name = re.search(r'<NAME>(.*?)(?:<|\r|\n)', bloco, flags=re.IGNORECASE)

            if m_valor:
                valor_num = float(m_valor.group(1).replace(',', '.'))
                # Em extratos bancários OFX, saídas/despesas são negativas
                if valor_num < 0:
                    data_val = datetime.strptime(m_data.group(1), '%Y%m%d').date() if m_data else date.today()
                    descricao = (m_memo.group(1) if m_memo else (m_name.group(1) if m_name else 'Lançamento OFX')).strip()
                    valor = Decimal(str(abs(valor_num))).quantize(Decimal('0.01'))
                    linhas_extraidas.append((data_val, descricao, valor, '', ''))

    return linhas_extraidas

@login_required
def exportar_despesas(request):
    eh_modelo = request.GET.get('modelo') == '1'
    mes_atual = int(request.GET.get('mes', datetime.now().month))
    ano_atual = int(request.GET.get('ano', datetime.now().year))

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Despesas"

    cabecalhos = ['Data', 'Descrição', 'Valor', 'Categoria', 'Forma de Pagamento']
    ws.append(cabecalhos)

    estilo_header = Font(bold=True, color="FFFFFF")
    fundo_header = PatternFill(start_color="5B9BD5", end_color="5B9BD5", fill_type="solid")
    for col_num in range(1, 6):
        celula = ws.cell(row=1, column=col_num)
        celula.font = estilo_header
        celula.fill = fundo_header

    if eh_modelo:
        ws.append([date.today().strftime('%d/%m/%Y'), 'Supermercado Guanabara', 150.50, 'Alimentação', 'PIX'])
        ws.append([date.today().strftime('%d/%m/%Y'), 'Uber Viagem', 24.90, '', 'Cartão de Crédito'])
        nome_arquivo = "modelo_importacao_despesas.xlsx"
    else:
        despesas = Despesa.objects.filter(
            usuario=request.user,
            data__month=mes_atual,
            data__year=ano_atual
        ).select_related('categoria', 'forma_pagamento').order_by('-data')

        for d in despesas:
            ws.append([
                d.data.strftime('%d/%m/%Y'),
                d.descricao,
                float(d.valor),
                d.categoria.nome if d.categoria else '',
                d.forma_pagamento.nome if d.forma_pagamento else ''
            ])
        nome_arquivo = f"despesas_{mes_atual:02d}_{ano_atual}.xlsx"

    for col in ws.columns:
        max_len = max(len(str(cell.value or '')) for cell in col)
        ws.column_dimensions[col[0].column_letter].width = max(max_len + 4, 15)

    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename="{nome_arquivo}"'
    wb.save(response)
    return response

@login_required
def importar_despesas(request):
    categorias = Categoria.objects.all().order_by('nome')
    formas_pagamento = FormaDePagamento.objects.all().order_by('nome')

    if request.method == 'POST':
        acao = request.POST.get('acao')

        if acao == 'analisar':
            arquivo = request.FILES.get('arquivo')
            if not arquivo:
                return render(request, 'despesas/importar.html', {
                    'erro': 'Selecione um arquivo (.xlsx, .csv ou .ofx) antes de continuar.'
                })

            extensao_valida = arquivo.name.lower().endswith(('.xlsx', '.csv', '.ofx'))
            if not extensao_valida:
                return render(request, 'despesas/importar.html', {
                    'erro': 'Formato não suportado. Envie uma planilha Excel (.xlsx), CSV (.csv) ou extrato bancário (.ofx).'
                })

            linhas = _extrair_linhas_arquivo(arquivo)
            if not linhas:
                return render(request, 'despesas/importar.html', {
                    'erro': 'Nenhuma despesa válida foi encontrada no arquivo. Verifique se as colunas seguem o modelo (Data, Descrição, Valor).'
                })

            itens_revisao = []
            qtd_automaticas = 0

            for data_val, descricao, valor, cat_planilha, pag_planilha in linhas:
                categoria_obj = None
                foi_automatica = False

                if cat_planilha:
                    categoria_obj, _ = Categoria.objects.get_or_create(nome=cat_planilha)
                    foi_automatica = True
                else:
                    categoria_obj = sugerir_categoria(descricao, request.user)
                    if categoria_obj:
                        foi_automatica = True

                if foi_automatica:
                    qtd_automaticas += 1

                pagamento_obj = None
                if pag_planilha:
                    pagamento_obj, _ = FormaDePagamento.objects.get_or_create(nome=pag_planilha)

                itens_revisao.append({
                    'data': data_val.strftime('%Y-%m-%d'),
                    'descricao': descricao,
                    'valor': f"{valor:.2f}",
                    'categoria_id': categoria_obj.id if categoria_obj else '',
                    'forma_pagamento_id': pagamento_obj.id if pagamento_obj else '',
                    'automatica': foi_automatica,
                })

            # Recarrega categorias caso alguma nova tenha sido criada pelo categorizador
            categorias = Categoria.objects.all().order_by('nome')
            formas_pagamento = FormaDePagamento.objects.all().order_by('nome')

            return render(request, 'despesas/importar.html', {
                'itens_revisao': itens_revisao,
                'qtd_automaticas': qtd_automaticas,
                'total_itens': len(itens_revisao),
                'categorias': categorias,
                'formas_pagamento': formas_pagamento,
            })

        elif acao == 'confirmar':
            total = int(request.POST.get('total_itens', 0))
            novas_despesas = []
            primeira_data = None

            for i in range(total):
                if not request.POST.get(f'incluir_{i}'):
                    continue
                descricao = request.POST.get(f'descricao_{i}', '').strip()
                valor = _converter_valor(request.POST.get(f'valor_{i}'))
                data_val = _converter_data(request.POST.get(f'data_{i}'))
                cat_id = request.POST.get(f'categoria_{i}') or None
                pag_id = request.POST.get(f'forma_pagamento_{i}') or None

                if descricao and valor:
                    if not primeira_data:
                        primeira_data = data_val
                    novas_despesas.append(
                        Despesa(
                            usuario=request.user,
                            data=data_val,
                            descricao=descricao,
                            valor=valor,
                            categoria_id=cat_id,
                            forma_pagamento_id=pag_id,
                        )
                    )

            if novas_despesas:
                with transaction.atomic():
                    Despesa.objects.bulk_create(novas_despesas)
                url_destino = f"{reverse('listar')}?mes={primeira_data.month}&ano={primeira_data.year}"
                return redirect(url_destino)

            return redirect('listar')

    return render(request, 'despesas/importar.html')

# =====================================================================
# API VIEWSETS (REST)
# =====================================================================

class CategoriaViewSet(viewsets.ModelViewSet):
    queryset = Categoria.objects.all()
    serializer_class = CategoriaSerializer
    permission_classes = [IsAuthenticated]

class FormaDePagamentoViewSet(viewsets.ModelViewSet):
    queryset = FormaDePagamento.objects.all()
    serializer_class = FormaDePagamentoSerializer
    permission_classes = [IsAuthenticated]

class DespesaViewSet(viewsets.ModelViewSet):
    serializer_class = DespesaSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Despesa.objects.filter(usuario=self.request.user)

    def perform_create(self, serializer):
        serializer.save(usuario=self.request.user)

    @method_decorator(cache_page(60 * 5))
    @method_decorator(vary_on_cookie)
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

class RendaViewSet(viewsets.ModelViewSet):
    serializer_class = RendaSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Renda.objects.filter(usuario=self.request.user)

    def perform_create(self, serializer):
        serializer.save(usuario=self.request.user)