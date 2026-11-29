import unicodedata
from .models import Despesa, Categoria

REGRAS_PALAVRAS_CHAVE = {
    'Alimentação': [
        'IFOOD', 'IFD*', 'UBER EATS', 'RAPPI', 'SUPERMERCADO', 'MERCADO',
        'ATACADAO', 'ASSAI', 'GUANABARA', 'MUNDIAL', 'PADARIA', 'RESTAURANTE',
        'LANCHE', 'BURGER', 'PIZZA', 'ACOUGUE', 'HORTIFRUTI', 'CAFE'
    ],
    'Transporte': [
        'UBER', '99APP', '99POP', 'POSTO', 'COMBUSTIVEL', 'GASOLINA',
        'ETANOL', 'ESTACIONAMENTO', 'PEDAGIO', 'SEM PARAR', 'METRO',
        'BILHETE UNICO', 'PASSAGEM', 'ONIBUS'
    ],
    'Moradia': [
        'ALUGUEL', 'CONDOMINIO', 'IPTU', 'LIGHT', 'ENEL', 'AGUAS',
        'CEDAE', 'GAS', 'NATURGY', 'CLARO', 'VIVO', 'TIM', 'OI',
        'INTERNET', 'FIBRA'
    ],
    'Saúde': [
        'FARMACIA', 'DROGARIA', 'DROGASIL', 'PACHECO', 'RAIA', 'VENANCIO',
        'EXAME', 'LABORATORIO', 'CONSULTA', 'UNIMED', 'AMIL', 'BRADESCO SAUDE',
        'DENTISTA', 'HOSPITAL', 'CLINICA'
    ],
    'Lazer': [
        'NETFLIX', 'SPOTIFY', 'PRIME VIDEO', 'DISNEY', 'HBO', 'MAX',
        'YOUTUBE', 'CINEMA', 'INGRESSO', 'STEAM', 'PLAYSTATION', 'XBOX'
    ],
    'Educação': [
        'FACULDADE', 'UNIVERSIDADE', 'CURSO', 'LIVRARIA', 'UDEMY',
        'ALURA', 'MENSALIDADE', 'ESCOLA'
    ],
    'Compras': [
        'AMAZON', 'MERCADO LIVRE', 'MERCADOLIVRE', 'SHOPEE', 'SHEIN',
        'MAGALU', 'AMERICANAS', 'RENNER', 'CEA', 'RIACHUELO'
    ],
}


def normalizar_texto(texto):
    """Remove acentos, converte para maiúsculas e limpa espaços extras."""
    if not texto:
        return ''
    sem_acento = ''.join(
        c for c in unicodedata.normalize('NFD', str(texto).upper())
        if unicodedata.category(c) != 'Mn'
    )
    return ' '.join(sem_acento.split())


def sugerir_categoria(descricao, usuario):
    """
    Sugere uma Categoria para a despesa em duas etapas:
    1. Histórico de lançamentos anteriores do próprio usuário.
    2. Dicionário de palavras-chave do dia a dia.
    Retorna o objeto Categoria ou None caso não identifique.
    """
    if not descricao or not str(descricao).strip():
        return None

    descricao_limpa = str(descricao).strip()

    # 1ª Camada: Aprendizado com o histórico recente do próprio usuário
    historico = (
        Despesa.objects
        .filter(
            usuario=usuario,
            descricao__iexact=descricao_limpa,
            categoria__isnull=False
        )
        .select_related('categoria')
        .order_by('-id')
        .first()
    )
    if historico:
        return historico.categoria

    # 2ª Camada: Regras por palavras-chave
    texto_normalizado = normalizar_texto(descricao_limpa)
    for nome_categoria, palavras in REGRAS_PALAVRAS_CHAVE.items():
        if any(palavra in texto_normalizado for palavra in palavras):
            categoria, _ = Categoria.objects.get_or_create(nome=nome_categoria)
            return categoria

    return None