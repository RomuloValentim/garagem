"""
STUB — extração de dados do CRLV via OCR ainda não implementada.

Quando integrarmos um serviço de OCR de verdade (Google Vision, AWS Textract, etc.),
essa é a única função que precisa mudar. Quem chama (o service de veículo) só
precisa saber: manda o arquivo, recebe um dict com os campos extraídos (ou None
se não conseguiu extrair).

Contrato esperado quando isso virar de verdade:
    extrair_dados_crlv(arquivo) -> dict com placa, renavam, chassi, marca, modelo, ano
    (ou levanta OCRIndisponivelError se o serviço externo falhar)

Enquanto isso não existe, o cadastro de veículo funciona 100% preenchendo os
campos manualmente — o usuário não fica bloqueado esperando essa funcionalidade.
"""


# erro que a rota captura e transforma em resposta 501 ("ainda não disponível")
class OCRIndisponivelError(Exception):
    pass


def extrair_dados_crlv(arquivo):
    # TODO: chamar uma API de OCR de verdade aqui e mapear o retorno pros campos do Veiculo.
    raise OCRIndisponivelError(
        "Extração automática do CRLV ainda não está disponível. Cadastre o veículo preenchendo os campos manualmente."
    )
