# -*- coding: utf-8 -*-

import requests
import errno
import csv
import time
import os
import re
import json
import pprint

from pathlib import Path

from collections import OrderedDict
from bs4 import BeautifulSoup


# 1ª função UTILITÁRIA
def get_http(url):
    try:
        return requests.get(url)
    except(requests.HTTPError, requests.RequestException,
           requests.ConnectionError, requests.Timeout) as e:
        print(str(e))
        pass
    except Exception as e:
        raise

# 2ª função UTILITÁRIA
def get_empenho_from_string(palavra):
   numeros = []
   numeros = re.findall(r'\d+', palavra)
   return numeros[4]

def get_pos_palavra(palavra, texto):
    return texto.find(palavra)

#
def get_lista_receitas_municipio(content):
    time.sleep(1)
    lista_receitas  = []
    soup = BeautifulSoup(content, 'html5lib')
    div_total = soup.find('div', {'id': 'favorecidosDados'})
    #print(div_total)
    h3 = div_total.find('h3')
    #print(h3.text)
    div_monta_tabela =  soup.find('div', {'id': 'montaTabela'})
    #print(div_monta_tabela)
    rows = iter( div_monta_tabela.tbody.find_all('tr') )
    linhas = div_monta_tabela.tbody.find_all('tr')
    for linha in linhas:
        colunas = linha.find_all('td')
        colunas = [x.text.strip() for x in colunas]
        #print(colunas)
        dic_receitas = {}
        #print(colunas[0], colunas[1])
        dic_receitas['receita'] = colunas[0]
        dic_receitas['valor_recebido'] = colunas[1]
        lista_receitas.append(dic_receitas)
    return lista_receitas

def get_lista_despesas_municipio(cod_municipio, ano, content):
    time.sleep(1)
    lista_despesas  = []
    soup = BeautifulSoup(content, 'html5lib')
    div_total = soup.find('div', {'id': 'favorecidosDados'})
    #print(div_total)
    div_monta_tabela =  soup.find('div', {'id': 'montaTabela'})
    #print(div_monta_tabela)
    #rows = iter( div_monta_tabela.tbody.find_all('tr') )
    trs = div_monta_tabela.tbody.find_all('tr')
    #print('tipo linhas', type(trs) )
    for tr in trs:
        tds = tr.find_all('td')
        #print(type(tds))
        tag_a = tds[1].find('a')
        #print('tag_a:', tag_a)
        #print('texto: ', tag_a.text)
        #print('link:' , tag_a.get('href') )

        prefix = 'http://www.tcm.ce.gov.br'
        sufix = '/transparencia/index.php/municipios/objeto/cdelem/39/mun/128/versao/2013/de_elemento_od/Outros+Servi%E7os+de+Terceiros+-+Pessoa+Jur%EDdica'

        colunas = [x.text.strip() for x in tds]
        #print(colunas)
        dic_despesas = {}
        #print(colunas[0], colunas[1], colunas[2])
        codigo_tipo_despesa = colunas[0]
        dic_despesas['cod_tipo_despesa'] = codigo_tipo_despesa
        dic_despesas['cod_municipio'] = cod_municipio
        dic_despesas['tipo_despesa'] = colunas[1]
        link_despesa = prefix + str(tag_a.get('href'))
        #print('link despesa:' , link_despesa)
        dic_despesas['link_tipo_despesa'] = link_despesa
        dic_despesas['valor_pago'] = colunas[2]
        dic_despesas['ano'] = ano
        lista_despesas.append(dic_despesas)

    #percorre todoas as despesas e salva o arquivo de cada uma
    for d in lista_despesas:
        link_temp = d['link_tipo_despesa']
        cod_tipo_despesa_temp = d['cod_tipo_despesa']
        print('acesso d link despesa', link_temp)
        print('acesso d cod tipo despesa ', cod_tipo_despesa_temp)
        lista_temp = []
        lista_temp = get_detalhes_item_despesa(ano, cod_tipo_despesa_temp, link_temp )
        print('lista temp: ')
        print(lista_temp)
        #gerar_arquivo_detalhes_item_despesas(cod_municipio, codigo_tipo_despesa, ano, lista_temp)
    return lista_despesas

def get_detalhes_item_despesa(ano_relativo, codigo_tipo_despesa, link):
    time.sleep(1)
    lista_itens_despesas = []
    r = get_http(link)
    if r:
        content = r.text
        soup = BeautifulSoup(content, 'html5lib')
        div_monta_tabela = soup.find('div', {'id': 'montaTabela'})
        # print(div_monta_tabela)
        rows = iter(div_monta_tabela.tbody.find_all('tr'))
        linhas = div_monta_tabela.tbody.find_all('tr')
        indice_linha = 0
        for linha in linhas:
            indice_linha = + 1
            colunas = linha.find_all('td')
            tag_a_cpf = colunas[0].find('a')
            # print('tag_a:', tag_a)
            # print('texto: ', tag_a.text)
            # print('link:', tag_a.get('href'))
            prefix = 'http://www.tcm.ce.gov.br'
            link_cpf_cnpj = prefix + str(tag_a_cpf.get('href'))
            # print('link cpf:', link_cpf_cnpj)
            '''
            tag_a_favorecido = colunas[1].find('a')
            link_favorecido = prefix + str(tag_a_favorecido.get('href'))
            Eprint('link favorecido:', link_cpf_cnpj)'''

            colunas = [x.text.strip() for x in colunas]
            # print(colunas)
            dic_detalhes_terceiros = OrderedDict()
            # print(colunas[0], colunas[1], colunas[2] )
            pos_cod_neg = get_pos_palavra('cod_neg/', link_cpf_cnpj)
            pos_cod_mun = get_pos_palavra('/mun/', link_cpf_cnpj)

            cpf_cnpj_formated = link_cpf_cnpj[pos_cod_neg + 8: pos_cod_mun]
            print('cpf_cnpj_formated', cpf_cnpj_formated)
            primary_key = ''
            if (cpf_cnpj_formated.isdigit()):
                print('is digit')
                primary_key = str(cpf_cnpj_formated) +  cod_municipio + ano_relativo + codigo_tipo_despesa

            else:
                print('is not digit')
                primary_key = str(indice_linha)  + cod_municipio + ano_relativo + codigo_tipo_despesa

            dic_detalhes_terceiros['primary_key'] = primary_key
            dic_detalhes_terceiros['cod_municipio'] = cod_municipio
            dic_detalhes_terceiros['ano'] = ano_relativo
            dic_detalhes_terceiros['cod_tipo_despesa'] = codigo_tipo_despesa
            dic_detalhes_terceiros['cpf_cnpj'] = colunas[0]
            dic_detalhes_terceiros['link_cpf_cnpj'] = link_cpf_cnpj
            dic_detalhes_terceiros['favorecido'] = colunas[1]
            dic_detalhes_terceiros['valor_pago'] = colunas[2]

            lista_itens_despesas.append(dic_detalhes_terceiros)
    return lista_itens_despesas


def get_detalhes_favorecido(primary_key, cpf_cnpj, link_favorecido):
    lista_detalhes_favorecido = []
    time.sleep(1)

    r = get_http(link_favorecido)
    if r:
        content = r.text
        soup = BeautifulSoup(content, 'html5lib')
        div_monta_tabela = soup.find('div', {'id': 'montaTabela'})
        # print(div_monta_tabela)

        rows = iter(div_monta_tabela.tbody.find_all('tr'))

        linhas = div_monta_tabela.tbody.find_all('tr')
        for linha in linhas:
            dic_detalhes_item_favorecido = {}

            columns = linha.find_all('td')
            #print('columns[0].text ', type(columns[0]))
            #print('columns[0].text ', columns[0].text)

            colunas = [x.text.strip() for x in columns]
            #print(colunas)
            #print('colunas[0].text ', colunas[0])
            #print('colunas[2].text ', colunas[2])

            data = colunas[0]
            valor = colunas[2]

            textoCol1 = columns[1].text
            #print('colunas1:', textoCol1)

            pos_cod_desp = textoCol1.find('Cód. da Despesa: ')
            #print('pos_cod_desp ', pos_cod_desp)
            cod_despesa = textoCol1[pos_cod_desp +17 : pos_cod_desp + 25]
            print('cod_despesa', cod_despesa)
            pos_cod_empenho = textoCol1.find('Empenho: ')
            #print('pos_cod_emp ', pos_cod_empenho)
            descricao = textoCol1[:pos_cod_desp]
            print('descricao: ', descricao)
            #print('pos_fim_cod_emp ', pos_cod_empenho)
            texto_empenho = textoCol1[pos_cod_empenho + 9:pos_cod_empenho + 16]
            print('empenho: ', texto_empenho)
            pos_favorecido = textoCol1.find('Município')
            print('pos_favorecido:', pos_favorecido)

            texto_favorecido_bruto = textoCol1[pos_favorecido+11: ]
            #print('favorecido bruto: ', texto_favorecido_bruto)
            pos_after_favorecido = get_pos_palavra('Despesa:', texto_favorecido_bruto)
            texto_favorecido = texto_favorecido_bruto[:pos_after_favorecido]

            pattern1 = re.compile(r'[\n\r\t]')
            pattern2 = re.compile(r'^\s+')
            texto_favorecido_tratado1 = pattern1.sub("", texto_favorecido)
            print('favorecido : ', texto_favorecido_tratado1)

            texto_favorecido_tratado2 = pattern2.sub("", texto_favorecido_tratado1)
            print('favorecido tratado 2: ', texto_favorecido_tratado2)

            #os 3 primeiros serao a chave que ligara o tipo de despesa e o municipio
            dic_detalhes_item_favorecido['foreign_key'] = primary_key
            dic_detalhes_item_favorecido['cpf_cnpj'] = cpf_cnpj
            dic_detalhes_item_favorecido['mun_cod'] = cod_municipio
            dic_detalhes_item_favorecido['ano'] = ano
            dic_detalhes_item_favorecido['data'] = data
            dic_detalhes_item_favorecido['descricao'] = descricao
            dic_detalhes_item_favorecido['cod_despesa'] = cod_despesa
            dic_detalhes_item_favorecido['empenho'] = texto_empenho
            dic_detalhes_item_favorecido['favorecido'] = texto_favorecido_tratado2
            dic_detalhes_item_favorecido['valor_pago'] = valor
            lista_detalhes_favorecido.append(dic_detalhes_item_favorecido)

    return lista_detalhes_favorecido

def gerar_arquivo_despesa(caminho, nome_arquivo_despesa, lista_despesa):
    complete_name = os.path.join(caminho, nome_arquivo_despesa)
    print('salvando arquivo despesa em... : ', complete_name)
    with open(complete_name, 'w', encoding='UTF-8', newline='\n', ) as out_despesa:
        headers = ['cod_tipo_despesa','cod_municipio', 'tipo_despesa', 'link_tipo_despesa', 'valor_pago', 'ano']
        writer = csv.DictWriter(out_despesa, delimiter="|", fieldnames=headers)
        writer.writeheader()
        writer.writerows(lista_despesa)

    out_despesa.close()

def ler_arquivo_despesa(caminho_arquivo, arquivo_despesa):
    lista_despesas = []
    caminho_completo  = os.path.join(caminho_arquivo, arquivo_despesa)
    print('lendo arquivo de despesas em....: ' , caminho_completo)
    with open(caminho_completo, 'r', encoding='utf-8') as file_in:
        reader = csv.DictReader(file_in, delimiter='|')
        for row in reader:
            lista_despesas.append(row)
    return lista_despesas

def ler_arquivo_item_detalhes_despesa(caminho, nome_arquivo_item_detalhes):
    results = []
    caminho_completo = os.path.join(caminho, nome_arquivo_item_detalhes)
    with open(caminho_completo, 'r', encoding='utf-8') as file_in:
        reader = csv.DictReader(file_in, delimiter = '|')
        #reader =  csv.reader(csv_in, delimiter = '|')
        for row in reader:
            results.append(row)
            #print(row)
    #print('results arquivo item detalhes despesa:', results)
    return results

def gerar_arquivo_receita(nomearquivo, lista_receita):
    with open(nome_arquivo_receita, 'w', encoding='UTF-8', newline='\n') as out_receita:
        headers = ['receita', 'valor_recebido']
        writer = csv.DictWriter(out_receita, delimiter="|", fieldnames=headers)
        writer.writeheader()
        writer.writerows(lista_receita)
    out_receita.close()

def gerar_arquivo_detalhes_item_despesas_v2(caminho, codigo_municipio, cod_despesa, ano, lista_itens_detalhes_despesa):
    nome_arquivo_item_detalhes = '%s_%s_item_detalhes_%s.csv' % (cod_municipio, cod_despesa, ano)
    complete_name = os.path.join(caminho, nome_arquivo_item_detalhes)
    print('salvando arquivo itens detalhes despesa em... : ', complete_name)
    with open(complete_name, 'w', encoding='UTF-8', newline='\n') as out_arquivo_itens_detalhes_despesa:
        headers = ['cod_municipio', 'cod_despesa', 'ano', 'cpf_cnpj', 'link_cpf_cnpj', 'favorecido', 'valor_pago']
        writer = csv.DictWriter(out_arquivo_itens_detalhes_despesa, delimiter="|", fieldnames=headers)
        writer.writeheader()
        writer.writerows(lista_itens_detalhes_despesa)
    out_arquivo_itens_detalhes_despesa.close()

def gerar_arquivo_detalhes_item_despesas_v3(caminho, nome_arquivo_item_detalhes, codigo_municipio, cod_tipo_despesa, ano, lista_itens_detalhes_despesa):
    complete_name = os.path.join(caminho, nome_arquivo_item_detalhes)
    print('salvando arquivo itens detalhes despesa em... : ', complete_name)
    with open(complete_name, 'w', encoding='UTF-8', newline='\n') as out_arquivo_itens_detalhes_despesa:
        headers = ['primary_key', 'cod_municipio', 'cod_tipo_despesa', 'ano', 'cpf_cnpj', 'link_cpf_cnpj', 'favorecido', 'valor_pago']
        writer = csv.DictWriter(out_arquivo_itens_detalhes_despesa, delimiter="|", fieldnames=headers)
        writer.writeheader()
        writer.writerows(lista_itens_detalhes_despesa)

    out_arquivo_itens_detalhes_despesa.close()

def gerar_arquivo_detalhes_favorecido(caminho, nome_arquivo_detalhes_favorecido, lista_itens_favorecido):
    complete_name = os.path.join(caminho, nome_arquivo_detalhes_favorecido)
    print('salvando arquivo itens detalhes do favorecido em... : ', complete_name)
    headers = ['foreign_key', 'cpf_cnpj', 'cod_despesa', 'mun_cod', 'ano', 'data', 'descricao', 'empenho', 'favorecido','valor_pago']
    with open(complete_name, 'w', encoding='UTF-8', newline='\n') as out_arquivo_detalhes_favorecido:
        writer = csv.DictWriter(out_arquivo_detalhes_favorecido, delimiter="|", fieldnames=headers)
        writer.writeheader()

        for item in lista_itens_favorecido:
            writer.writerows(item)

    out_arquivo_detalhes_favorecido.close()

def gerar_arquivo_detalhes_favorecido_v2(caminho, nome_arquivo_detalhes_favorecido, lista_itens_favorecido):
    # ver https://yos.io/2013/07/25/python-object-serialization-with-pickle/
    complete_name = os.path.join(caminho, nome_arquivo_detalhes_favorecido)
    print('salvando arquivo itens detalhes do favorecido em... : ', complete_name)

    with open(complete_name, 'w', encoding='UTF-8', newline='\n') as out_arquivo_detalhes_favorecido:
        headers = ['foreign_key', 'cpf_cnpj', 'cod_despesa', 'mun_cod', 'ano', 'data', 'descricao', 'empenho',
                   'favorecido', 'valor_pago']
        writer = csv.writer(out_arquivo_detalhes_favorecido)
        writer.writerows(lista_itens_favorecido)
    out_arquivo_detalhes_favorecido.close()

def mkdir(path):
    try:
        os.makedirs(path)
    except OSError as exc:
        if exc.errno == errno.EEXIST and os.path.isdir(path):
            pass
        else: raise

def split_cpf(cpf):
    cpf_splited = cpf.split('/')
    return cpf_splited[0]


if __name__ == '__main__':

    cod_municipio = '032'
    ano = '2022'
    municipio = 'CAMOCIM'

    tempo_inicio = time.time()
    print('inicio:' , tempo_inicio)

    for ano_int in range(2011, 2012):
        ano = str(ano_int)

        pagina_receitas_municipio = 'receitas/mun/%s/versao/%s'%(cod_municipio, ano)
        #pagina_despesas_municipio = 'http://www.tcm.ce.gov.br/transparencia/index.php/municipios/despesas/mun/%s/versao/%s'%(cod_municipio, ano)
        pagina_despesas_municipio = 'https://municipios-transparencia.tce.ce.gov.br/index.php/municipios/despesas/mun/%s/versao/%s' % (cod_municipio, ano)

        nome_arquivo_receita = '%s_receitas_%s.csv' % (municipio, ano)
        nome_arquivo_despesa = '%s_despesas_%s.csv' % (municipio, ano)
        nome_arquivo_detalhes = '%s_detalhes_despesa_%s.csv' % (municipio, ano)

        caminho = 'municipios\\' + municipio + '\\' + ano + '\\'
        caminho_arquivo_despesas = Path(caminho)
        print('my file: ', caminho_arquivo_despesas)

        '''
            # começar a leitura de receitas de um municipio
            r = get_http(pagina_receitas_municipio)
            if r:
                lista_receita = get_lista_receitas_municipio(r.text)
                print('------------lendo receitas do municipio : %s   para o ano:  %s ------------'%(municipio, ano) )
                print(lista_receita)
                print()
        '''

        #começar a leitura de despesas de um município
        r = get_http(pagina_despesas_municipio)
        if r:
            lista_despesa = get_lista_despesas_municipio(cod_municipio, ano, r.text)
            print('------------lendo despesas do municipio : %s  , codigo:%s,   para o ano: %s------------' %(municipio, cod_municipio, ano) )
            print(lista_despesa)
            print()
            if not os.path.exists(caminho):
                print('criando pasta: ', ano)
                mkdir(caminho)

            gerar_arquivo_despesa(caminho, nome_arquivo_despesa, lista_despesa)

        if caminho_arquivo_despesas.exists():
            print('caminho nome do arquivo existe: ', caminho_arquivo_despesas )
            lista_despesas_arquivo = []
            lista_despesas_arquivo = ler_arquivo_despesa(caminho_arquivo_despesas, nome_arquivo_despesa)

            lista_geral_detalhes_favorecido = []

            for despesa in lista_despesas_arquivo:
                temp_cod_tipo_despesa = despesa['cod_tipo_despesa']
                temp_link_tipo_despesa = despesa['link_tipo_despesa']
                temp_ano =  despesa['ano']
                print('temp_cod_tipo_despesa ', temp_cod_tipo_despesa)
                print('temp_link_tipo_despesa ', temp_link_tipo_despesa)
                print('temp_ano ', temp_ano)

                temp_lista_detalhes_item_despesa = get_detalhes_item_despesa(temp_ano, temp_cod_tipo_despesa, temp_link_tipo_despesa)
                print('temp_lista_detalhes_item_despesa :' , temp_lista_detalhes_item_despesa)

                #gerar_arquivo_detalhes_item_despesas_v2(caminho, cod_municipio, temp_cod_tipo_despesa, temp_link_tipo_despesa)
                nome_arquivo_item_detalhes_temp = '%s_%s_arquivo_item_detalhes_despesa_%s.csv' % (cod_municipio, temp_cod_tipo_despesa, ano)

                gerar_arquivo_detalhes_item_despesas_v3(caminho, nome_arquivo_item_detalhes_temp, cod_municipio, temp_cod_tipo_despesa, ano, temp_lista_detalhes_item_despesa)
                lista_detalhes_item_despesa_leitura =  ler_arquivo_item_detalhes_despesa(caminho, nome_arquivo_item_detalhes_temp)

                for detalhe_favorecido in lista_detalhes_item_despesa_leitura:
                    temp2_primary_key = detalhe_favorecido['primary_key']
                    temp2_cpf_cnpj = detalhe_favorecido['cpf_cnpj']
                    temp2_link_cpf_cnpj = detalhe_favorecido['link_cpf_cnpj']

                    lista_temp_detalhes_favorecido = get_detalhes_favorecido(temp2_primary_key, temp2_cpf_cnpj, temp2_link_cpf_cnpj)
                    nome_arquivo_detalhes_favorecido_temp = '%s_detalhes_favorecido_%s.csv' % (temp2_primary_key, ano)

                    lista_geral_detalhes_favorecido.append(lista_temp_detalhes_favorecido)
                    #gerar_arquivo_detalhes_favorecido(caminho, nome_arquivo_detalhes_favorecido_temp, lista_temp_detalhes_favorecido)
        else:
            print('caiu else')

        nome_arquivo_detalhes_favorecido_geral = '%s_detalhes_favorecido_%s.csv' % (cod_municipio, ano)

        print('tamanho da lista de favorecidos ', len(lista_geral_detalhes_favorecido))

        gerar_arquivo_detalhes_favorecido(caminho, nome_arquivo_detalhes_favorecido_geral, lista_geral_detalhes_favorecido)

        tempo_fim = time.time()
        print('fim:', tempo_fim)




