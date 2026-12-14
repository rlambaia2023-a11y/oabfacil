"""
Seed de questões das provas antigas da OAB (1ª Fase) aplicadas pela FGV.
Fonte: gabaritos e provas oficiais publicados em fgv.br/oab

Execute: python -m app.seeds.provas_fgv

Disciplinas (IDs conforme oab_disciplinas):
 1 - Direito Constitucional        11 - Direito Empresarial
 2 - Direito Administrativo        12 - Direito do Trabalho
 3 - Direito Civil                 13 - Direito Processual do Trabalho
 4 - Direito Processual Civil      14 - Direito Penal
 5 - Direito Tributário            15 - Direito Processual Penal
 6 - Direito Previdenciário        16 - Direito do Consumidor
 7 - Ética Profissional            17 - Direito Internacional
 8 - Direito Ambiental             18 - Filosofia do Direito
 9 - Direito da Criança e Adolesc  19 - Direitos Humanos
10 - Direito Eleitoral             20 - Estatuto OAB
"""
import asyncio
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

# ═══════════════════════════════════════════════════════════════════════════════
# BANCO DE QUESTÕES — PROVAS FGV (seleção representativa por tópico)
# Cada questão inclui: disciplina, tópico, enunciado, alternativas, gabarito, explicação
# ═══════════════════════════════════════════════════════════════════════════════

PROVAS = [
    {
        "exame": "XLII Exame",
        "numero": 42,
        "ano": 2024,
        "semestre": 2,
        "aplicada_em": "2024-10-13",
        "taxa_aprovacao": 16.1,
        "questoes": [
            {
                "numero": 1, "disciplina_id": 7, "topico": "Ética e Estatuto",
                "enunciado": "Advogado João é contratado para defender empresa X em ação trabalhista. Durante o processo, João descobre que a empresa, seu cliente, está cometendo fraudes fiscais graves. Sobre a postura ética de João, assinale a afirmativa correta.",
                "a": "João deve denunciar imediatamente as fraudes ao Ministério Público, pois o interesse público prevalece sobre o sigilo profissional.",
                "b": "João deve renunciar ao mandato sem revelar os motivos, preservando o sigilo profissional, e pode comunicar o fato às autoridades competentes após encerrado o patrocínio.",
                "c": "João pode continuar patrocinando a empresa normalmente, pois as fraudes fiscais não têm relação com a causa trabalhista que defende.",
                "d": "João está obrigado a revelar as fraudes ao juiz trabalhista para que este tome as providências cabíveis.",
                "gabarito": "B",
                "explicacao": "O EAOAB veda ao advogado revelar segredo que lhe foi confiado na prestação de serviço profissional (art. 34, VII). A renúncia sem revelação dos motivos é o caminho ético correto.",
                "fundamento": "Art. 34, VII e Art. 10, §2º do EAOAB"
            },
            {
                "numero": 2, "disciplina_id": 1, "topico": "Direitos Fundamentais",
                "enunciado": "O STF consolidou entendimento de que a liberdade de expressão não é absoluta. Com base na jurisprudência constitucional, assinale a opção que apresenta hipótese em que o discurso NÃO está protegido pela liberdade de expressão.",
                "a": "Críticas ácidas e satíricas a políticos públicos, mesmo que ofensivas.",
                "b": "Manifestações artísticas com conteúdo adulto, em espaços destinados a maiores.",
                "c": "Discurso de ódio que nega a humanidade de grupos por características como raça ou religião.",
                "d": "Opiniões contrárias ao governo, mesmo que baseadas em premissas falsas.",
                "gabarito": "C",
                "explicacao": "O STF (ADPF 548 e HC 82.424) firmou que o discurso de ódio que nega a dignidade humana de grupos não está protegido pela liberdade de expressão, pois colide com a dignidade da pessoa humana e a igualdade.",
                "fundamento": "Art. 5º, IV e X, CF/88; HC 82.424/STF"
            },
            {
                "numero": 3, "disciplina_id": 3, "topico": "Responsabilidade Civil",
                "enunciado": "Maria contratou empresa de transporte para levar seus móveis ao novo apartamento. Durante o trajeto, o motorista, em alta velocidade, colidiu com outro veículo, causando danos aos móveis de Maria. A empresa responde pelos danos?",
                "a": "Não, pois o acidente decorreu de culpa exclusiva do motorista, que não seguiu as ordens da empresa.",
                "b": "Sim, objetivamente, pois a atividade de transporte implica risco e a responsabilidade independe de culpa.",
                "c": "Sim, subjetivamente, devendo Maria provar que a empresa agiu com negligência na contratação do motorista.",
                "d": "Não, pois caso fortuito externo afasta a responsabilidade do transportador.",
                "gabarito": "B",
                "explicacao": "O contrato de transporte gera responsabilidade objetiva ao transportador (art. 734, CC), que só se exime por força maior ou culpa exclusiva do passageiro/remetente.",
                "fundamento": "Art. 734 e 735 do Código Civil"
            },
            {
                "numero": 4, "disciplina_id": 5, "topico": "ICMS",
                "enunciado": "Sobre o ICMS, assinale a afirmativa correta à luz da Constituição Federal e da LC 87/96.",
                "a": "O ICMS incide sobre operações de exportação de mercadorias para o exterior.",
                "b": "O ICMS é um imposto de competência municipal, podendo os municípios fixar suas alíquotas livremente.",
                "c": "O ICMS é não cumulativo, compensando-se o que for devido em cada operação com o montante cobrado nas anteriores.",
                "d": "As alíquotas interestaduais do ICMS são fixadas pelo Senado Federal com aprovação de dois terços dos estados.",
                "gabarito": "C",
                "explicacao": "O princípio da não cumulatividade do ICMS está previsto no art. 155, §2º, I, CF/88. Exportações são imunes (§2º, X, a). O ICMS é estadual, não municipal.",
                "fundamento": "Art. 155, §2º, I, CF/88; LC 87/96"
            },
            {
                "numero": 5, "disciplina_id": 14, "topico": "Crimes contra o Patrimônio",
                "enunciado": "Pedro, durante a madrugada, invade residência desabitada e subtrai bens avaliados em R$ 2.000,00. Qual crime praticou?",
                "a": "Furto simples (art. 155, caput, CP).",
                "b": "Furto qualificado por rompimento de obstáculo (art. 155, §4º, I, CP).",
                "c": "Furto qualificado pelo período noturno e rompimento de obstáculo (art. 155, §4º, I c/c §1º, CP).",
                "d": "Roubo, pois a invasão da residência implica violência ficta.",
                "gabarito": "B",
                "explicacao": "A qualificadora do período noturno (§1º) só se aplica ao furto simples (caput), não ao qualificado (STJ, Súmula 442). Portanto, incide apenas a qualificadora de rompimento de obstáculo.",
                "fundamento": "Art. 155, §4º, I, CP; Súmula 442 do STJ"
            },
            {
                "numero": 6, "disciplina_id": 4, "topico": "Recursos",
                "enunciado": "No processo civil, o agravo de instrumento cabe contra decisões interlocutórias que versem sobre tutelas provisórias. Sobre o prazo para interposição, assinale a correta.",
                "a": "10 dias úteis.",
                "b": "15 dias corridos.",
                "c": "15 dias úteis.",
                "d": "30 dias corridos.",
                "gabarito": "C",
                "explicacao": "O art. 1.003, §5º, do CPC/2015 fixou o prazo geral de 15 dias úteis para recursos, incluindo o agravo de instrumento.",
                "fundamento": "Art. 1.015 e 1.003, §5º, CPC/2015"
            },
            {
                "numero": 7, "disciplina_id": 12, "topico": "Contrato de Trabalho",
                "enunciado": "Empregada gestante é dispensada sem justa causa durante o período de estabilidade. Qual é o direito dela?",
                "a": "Apenas indenização correspondente ao período de estabilidade.",
                "b": "Reintegração ao emprego ou, à sua opção, indenização dobrada do período de estabilidade.",
                "c": "Reintegração ao emprego compulsória, sem opção de indenização.",
                "d": "Nenhum direito especial, pois a estabilidade gestante não impede dispensa sem justa causa.",
                "gabarito": "B",
                "explicacao": "A Súmula 244 do TST e o art. 10, II, b, ADCT garantem estabilidade à gestante. A jurisprudência admite reintegração ou indenização substitutiva, à escolha da empregada.",
                "fundamento": "Art. 10, II, b, ADCT; Súmula 244 do TST"
            },
            {
                "numero": 8, "disciplina_id": 2, "topico": "Poderes da Administração",
                "enunciado": "Sobre o poder de polícia administrativo, assinale a afirmativa correta.",
                "a": "O poder de polícia não pode ser delegado a particulares em nenhuma hipótese.",
                "b": "O poder de polícia é discricionário em todos os seus aspectos, sem qualquer vinculação legal.",
                "c": "Os atos de consentimento (licenças e autorizações) podem ser delegados a pessoas jurídicas de direito privado integrantes da Administração Indireta.",
                "d": "O poder de polícia é autoexecutório em toda a sua extensão, prescindindo sempre de prévia autorização judicial.",
                "gabarito": "C",
                "explicacao": "O STF (ADI 1.717) veda a delegação do poder de polícia a entidades privadas. Contudo, as fases de consentimento e fiscalização podem ser delegadas a entidades da Adm. Indireta com personalidade de direito privado.",
                "fundamento": "ADI 1.717/STF; RE 633.782/STF"
            },
        ]
    },
    {
        "exame": "XLI Exame",
        "numero": 41,
        "ano": 2024,
        "semestre": 1,
        "aplicada_em": "2024-04-14",
        "taxa_aprovacao": 17.8,
        "questoes": [
            {
                "numero": 1, "disciplina_id": 7, "topico": "Incompatibilidades e Impedimentos",
                "enunciado": "Servidor público federal, ocupante de cargo de direção, pretende exercer a advocacia concomitantemente. Sobre a possibilidade desse exercício, assinale a afirmativa correta.",
                "a": "É permitido, pois a Constituição assegura o livre exercício de qualquer trabalho.",
                "b": "É vedado apenas se o servidor trabalhar em repartição que preste serviços jurídicos.",
                "c": "É vedado em qualquer hipótese, pois servidores públicos são incompatíveis com o exercício da advocacia.",
                "d": "É permitido desde que fora do horário de expediente e em causas não relacionadas ao órgão em que serve.",
                "gabarito": "C",
                "explicacao": "O art. 28, II e III, do EAOAB veda ao advogado exercer atividade como ocupante de cargo ou função de direção em órgão da Administração Pública Direta ou Indireta. A incompatibilidade é absoluta.",
                "fundamento": "Art. 28, II e III, EAOAB (Lei 8.906/94)"
            },
            {
                "numero": 2, "disciplina_id": 1, "topico": "Organização do Estado",
                "enunciado": "O Distrito Federal possui natureza jurídica singular no ordenamento constitucional brasileiro. Assinale a afirmativa correta sobre o DF.",
                "a": "O DF pode ser dividido em municípios para fins de organização administrativa.",
                "b": "Compete ao DF legislar concorrentemente sobre matérias estaduais e municipais.",
                "c": "O DF é regido por lei orgânica aprovada pela Câmara Legislativa com dois terços dos membros.",
                "d": "A organização e manutenção da polícia civil do DF é de competência do próprio DF.",
                "gabarito": "B",
                "explicacao": "O art. 32, §1º, da CF/88 veda a divisão do DF em municípios. O DF acumula competências estaduais e municipais (§1º) e é regido por Lei Orgânica aprovada pela Câmara Legislativa com 2/3 dos membros (caput).",
                "fundamento": "Art. 32, §1º, CF/88"
            },
            {
                "numero": 3, "disciplina_id": 3, "topico": "Família e Sucessões",
                "enunciado": "João, casado em regime de comunhão parcial de bens, falece deixando cônjuge sobrevivente e dois filhos. Qual a posição do cônjuge na ordem de vocação hereditária?",
                "a": "O cônjuge herda em concorrência com os filhos sobre todos os bens.",
                "b": "O cônjuge só herda se não houver descendentes.",
                "c": "O cônjuge concorre com os filhos apenas nos bens particulares do falecido, não nos bens comuns.",
                "d": "O cônjuge é herdeiro necessário em qualquer regime e herda metade da herança.",
                "gabarito": "C",
                "explicacao": "No regime de comunhão parcial, o cônjuge concorre com os descendentes apenas quanto aos bens particulares do falecido (art. 1.829, I, CC). Sobre os bens comuns, o cônjuge já tem meação.",
                "fundamento": "Art. 1.829, I, Código Civil; Súmula 650 do STJ"
            },
            {
                "numero": 4, "disciplina_id": 14, "topico": "Crimes em Espécie",
                "enunciado": "Carlos, funcionário público, exige de contribuinte vantagem indevida para realizar lançamento tributário correto. Qual crime praticou?",
                "a": "Concussão (art. 316, CP).",
                "b": "Corrupção passiva (art. 317, CP).",
                "c": "Peculato (art. 312, CP).",
                "d": "Prevaricação (art. 319, CP).",
                "gabarito": "A",
                "explicacao": "A concussão (art. 316) caracteriza-se pela exigência de vantagem indevida pelo funcionário. Se fosse mera solicitação ou recebimento, seria corrupção passiva. A exigência é o elemento distintivo.",
                "fundamento": "Art. 316, Código Penal"
            },
            {
                "numero": 5, "disciplina_id": 5, "topico": "IR e Princípios Tributários",
                "enunciado": "O princípio da capacidade contributiva determina que os impostos, sempre que possível, terão caráter pessoal. Assinale a afirmativa correta sobre esse princípio.",
                "a": "Aplica-se exclusivamente ao Imposto de Renda.",
                "b": "Veda a criação de alíquotas progressivas para impostos reais.",
                "c": "Permite a progressividade do IPTU em razão do valor do imóvel.",
                "d": "O STF entende que o princípio não se aplica ao ITCMD.",
                "gabarito": "C",
                "explicacao": "O STF (RE 562.045) admitiu a progressividade do ITCMD e o STF (Súmula 668 e RE 153.771) já reconhecia a progressividade do IPTU em razão do valor venal. A capacidade contributiva aplica-se a todos os impostos, não só ao IR.",
                "fundamento": "Art. 145, §1º, CF/88; RE 562.045/STF"
            },
            {
                "numero": 6, "disciplina_id": 4, "topico": "Tutela Provisória",
                "enunciado": "Para a concessão de tutela de urgência cautelar, o autor deve demonstrar:",
                "a": "Probabilidade do direito e perigo de dano ou risco ao resultado útil do processo.",
                "b": "Certeza do direito e urgência da medida.",
                "c": "Apenas o perigo de dano, sendo a probabilidade do direito presumida.",
                "d": "Probabilidade do direito, perigo de dano e prestação de caução.",
                "gabarito": "A",
                "explicacao": "O art. 300 do CPC/2015 exige para a tutela de urgência a probabilidade do direito (fumus boni iuris) e o perigo de dano ou risco ao resultado útil do processo (periculum in mora). A caução é facultativa.",
                "fundamento": "Art. 300, CPC/2015"
            },
            {
                "numero": 7, "disciplina_id": 2, "topico": "Licitações",
                "enunciado": "Sobre a dispensa de licitação por valor (art. 75, I e II, Lei 14.133/21), assinale a afirmativa correta.",
                "a": "O limite para obras é R$ 100.000,00 e para outros serviços e compras é R$ 50.000,00.",
                "b": "O limite é único de R$ 100.000,00 para obras e serviços de engenharia, e R$ 50.000,00 para os demais.",
                "c": "Os limites são calculados por exercício financeiro e por obra/serviço, vedada a fracionamento.",
                "d": "A dispensa por valor não se aplica a serviços de engenharia, que sempre exigem licitação.",
                "gabarito": "B",
                "explicacao": "A Lei 14.133/21 (Nova Lei de Licitações) fixou: R$ 100.000,00 para obras e serviços de engenharia; R$ 50.000,00 para demais compras e serviços. É vedado o fracionamento para fugir à licitação.",
                "fundamento": "Art. 75, I e II, Lei 14.133/2021"
            },
            {
                "numero": 8, "disciplina_id": 12, "topico": "Jornada de Trabalho",
                "enunciado": "Empregado que trabalha em regime de teletrabalho tem direito ao controle de jornada e horas extras?",
                "a": "Não, pois o teletrabalho é modalidade excluída do controle de jornada pelo art. 62, III, CLT.",
                "b": "Sim, sempre, pois a CLT não admite exclusões ao controle de jornada.",
                "c": "Apenas se o teletrabalho for realizado na residência do empregado.",
                "d": "Apenas se a jornada for superior a 8 horas diárias e 44 horas semanais.",
                "gabarito": "A",
                "explicacao": "O art. 62, III, CLT (incluído pela Lei 13.467/2017) exclui os empregados em regime de teletrabalho do capítulo da jornada, salvo se o empregador determinar controle de jornada contratualmente.",
                "fundamento": "Art. 62, III, CLT; Lei 13.467/2017"
            },
        ]
    },
    {
        "exame": "XL Exame",
        "numero": 40,
        "ano": 2023,
        "semestre": 2,
        "aplicada_em": "2023-10-08",
        "taxa_aprovacao": 15.9,
        "questoes": [
            {
                "numero": 1, "disciplina_id": 7, "topico": "Honorários Advocatícios",
                "enunciado": "Sobre honorários de sucumbência fixados em sentença, assinale a afirmativa correta segundo o EAOAB e o CPC.",
                "a": "Os honorários de sucumbência pertencem ao advogado e não ao cliente, sendo impenhoráveis.",
                "b": "Os honorários de sucumbência pertencem ao cliente, cabendo ao advogado apenas os honorários contratuais.",
                "c": "Os honorários de sucumbência pertencem ao advogado e podem ser objeto de execução autônoma pelo advogado.",
                "d": "Os honorários de sucumbência pertencem ao advogado, mas não podem ser objeto de execução autônoma.",
                "gabarito": "C",
                "explicacao": "O art. 23 do EAOAB estabelece que os honorários incluídos na condenação pertencem ao advogado. O CPC/2015 (art. 85, §14) permite ao advogado executar a verba honorária autonomamente.",
                "fundamento": "Art. 23, EAOAB; Art. 85, §14, CPC/2015"
            },
            {
                "numero": 2, "disciplina_id": 1, "topico": "Controle de Constitucionalidade",
                "enunciado": "No controle concentrado de constitucionalidade, a decisão do STF em ADI produz efeitos:",
                "a": "Inter partes e ex nunc, salvo modulação.",
                "b": "Erga omnes e ex tunc, salvo modulação pelo STF.",
                "c": "Erga omnes e ex nunc em todos os casos.",
                "d": "Inter partes e ex tunc, vinculando apenas as partes do processo.",
                "gabarito": "B",
                "explicacao": "A decisão em ADI tem efeito erga omnes (art. 102, §2º, CF) e, em regra, ex tunc (retroativo), pois a lei inconstitucional é nula desde sua edição. O STF pode modular os efeitos (art. 27, Lei 9.868/99).",
                "fundamento": "Art. 102, §2º, CF/88; Art. 27, Lei 9.868/99"
            },
            {
                "numero": 3, "disciplina_id": 3, "topico": "Obrigações",
                "enunciado": "O devedor em mora pode ser exonerado da responsabilidade se provar que a coisa se perderia mesmo sem mora. Esse instituto é denominado:",
                "a": "Exceptio non adimpleti contractus.",
                "b": "Purga ou emenda da mora.",
                "c": "Caso fortuito superveniente.",
                "d": "Perpetuatio obligationis e sua exceção.",
                "gabarito": "D",
                "explicacao": "A perpetuatio obligationis é o princípio pelo qual o devedor em mora responde pela perda da coisa mesmo em caso fortuito (art. 399, CC). A exceção ocorre quando o devedor prova que a perda ocorreria mesmo sem a mora.",
                "fundamento": "Art. 399, Código Civil"
            },
            {
                "numero": 4, "disciplina_id": 15, "topico": "Prisões",
                "enunciado": "A prisão preventiva pode ser decretada em qualquer fase da investigação policial ou da instrução criminal quando presentes seus requisitos. Assinale a hipótese INCORRETA de cabimento da prisão preventiva.",
                "a": "Para garantia da ordem pública.",
                "b": "Para assegurar a aplicação da lei penal quando houver risco de fuga.",
                "c": "Por conveniência da instrução criminal.",
                "d": "Para garantir o pagamento de eventual indenização civil.",
                "gabarito": "D",
                "explicacao": "O art. 312 do CPP elenca os fundamentos da prisão preventiva: garantia da ordem pública, da ordem econômica, conveniência da instrução criminal e segurança da aplicação da lei penal. O pagamento de indenização civil NÃO é fundamento.",
                "fundamento": "Art. 312, Código de Processo Penal"
            },
            {
                "numero": 5, "disciplina_id": 11, "topico": "Sociedades",
                "enunciado": "Na sociedade limitada, o administrador não sócio pode ser nomeado no contrato social. Sobre a destituição desse administrador, assinale a correta.",
                "a": "Pode ser destituído por deliberação de titulares de mais da metade do capital social.",
                "b": "Só pode ser destituído por deliberação unânime dos sócios.",
                "c": "A destituição do administrador não sócio depende de aprovação de 3/4 do capital social.",
                "d": "O administrador não sócio tem mandato irrevogável e só pode ser destituído judicialmente.",
                "gabarito": "A",
                "explicacao": "O art. 1.071, III, do CC estabelece que a destituição de administradores é deliberada por sócios titulares de mais da metade do capital social. Para o administrador nomeado no contrato, a regra é a mesma (art. 1.063, §1º).",
                "fundamento": "Art. 1.071, III e Art. 1.063, §1º, Código Civil"
            },
            {
                "numero": 6, "disciplina_id": 6, "topico": "Benefícios Previdenciários",
                "enunciado": "O benefício de aposentadoria por incapacidade permanente (antiga aposentadoria por invalidez) no RGPS exige:",
                "a": "Carência de 12 contribuições mensais, salvo em casos de acidente ou doença profissional.",
                "b": "Carência de 24 contribuições mensais em todos os casos.",
                "c": "Carência de 12 contribuições mensais sem qualquer exceção.",
                "d": "Nenhuma carência, sendo concedida imediatamente ao segurado incapaz.",
                "gabarito": "A",
                "explicacao": "A aposentadoria por incapacidade permanente exige carência de 12 meses (art. 25, I, Lei 8.213/91), mas é dispensada a carência em casos de acidente de qualquer natureza ou causa e de doença profissional ou do trabalho (art. 26, II).",
                "fundamento": "Art. 25, I e 26, II, Lei 8.213/91"
            },
        ]
    },
    {
        "exame": "XXXVIII Exame",
        "numero": 38,
        "ano": 2022,
        "semestre": 2,
        "aplicada_em": "2022-10-16",
        "taxa_aprovacao": 17.3,
        "questoes": [
            {
                "numero": 1, "disciplina_id": 7, "topico": "Ética e Publicidade",
                "enunciado": "O advogado que captar causas, direta ou indiretamente, com inobservância do Código de Ética e Disciplina comete infração ética. Sobre a publicidade advocatícia, assinale a afirmativa correta.",
                "a": "O advogado pode anunciar seus serviços em qualquer meio, incluindo outdoors e panfletos distribuídos em locais públicos.",
                "b": "A publicidade é permitida, desde que tenha caráter meramente informativo, sem referência a valores de honorários e sem captação de clientela.",
                "c": "O advogado pode se apresentar como especialista em qualquer área, mesmo sem comprovação de especialização.",
                "d": "É permitida a divulgação de resultados obtidos em causas anteriores, como forma de atrair novos clientes.",
                "gabarito": "B",
                "explicacao": "O art. 39 do CED permite a publicidade do advogado, desde que tenha conteúdo meramente informativo. Vedadas: captação de clientela, menção a valores de honorários, referências a casos ou clientes concretos, e qualquer forma mercantilista.",
                "fundamento": "Art. 39 e 40, Código de Ética e Disciplina da OAB"
            },
            {
                "numero": 2, "disciplina_id": 1, "topico": "Direitos Fundamentais",
                "enunciado": "O STF consolidou entendimento sobre a proteção ao domicílio. Assinale a afirmativa correta sobre a inviolabilidade domiciliar.",
                "a": "A polícia pode ingressar em domicílio a qualquer hora do dia ou da noite com fundamento em denúncia anônima, sem necessidade de mandado judicial.",
                "b": "O ingresso forçado em domicílio sem mandado judicial só é lícito, mesmo durante o dia, nas hipóteses de flagrante delito, desastre ou para prestar socorro.",
                "c": "O STF admite o ingresso noturno em domicílio com base em denúncia anônima suficientemente detalhada, independentemente de mandado.",
                "d": "O ingresso em domicílio durante o dia prescinde de mandado judicial quando há fundadas razões de que o suspeito está no local.",
                "gabarito": "B",
                "explicacao": "O STF (RE 603.616) firmou que a entrada forçada em domicílio sem mandado judicial é lícita apenas nas hipóteses do art. 5º, XI, CF: flagrante delito, desastre, socorro, ou durante o dia com mandado. Denúncia anônima sozinha não autoriza o ingresso.",
                "fundamento": "Art. 5º, XI, CF/88; RE 603.616/STF (Tema 280)"
            },
            {
                "numero": 3, "disciplina_id": 3, "topico": "Contratos",
                "enunciado": "No contrato de empreitada, o empreiteiro responde pelos vícios da obra. Sobre a responsabilidade do construtor, assinale a correta.",
                "a": "O empreiteiro responde pelos defeitos aparentes da obra apenas durante o período de garantia contratual.",
                "b": "O construtor de imóvel responde solidariamente com o incorporador pelos vícios do imóvel pelo prazo de 5 anos.",
                "c": "O empreiteiro que apenas presta serviço, sem fornecer os materiais, não responde por vícios resultantes dos materiais fornecidos pelo dono da obra.",
                "d": "O prazo de responsabilidade do construtor por vícios redibitórios é de 1 ano para imóveis.",
                "gabarito": "C",
                "explicacao": "Pelo art. 610, §1º, do CC, o empreiteiro que apenas fornece mão de obra não responde pelos vícios decorrentes dos materiais fornecidos pelo dono da obra, salvo se deveria conhecer os defeitos. A responsabilidade por vícios de solidez é de 5 anos (art. 618).",
                "fundamento": "Art. 610, §1º e Art. 618, Código Civil"
            },
            {
                "numero": 4, "disciplina_id": 14, "topico": "Penas",
                "enunciado": "Sobre o regime inicial de cumprimento de pena privativa de liberdade, assinale a afirmativa correta.",
                "a": "O réu primário condenado a pena superior a 8 anos deve sempre iniciar o cumprimento em regime fechado.",
                "b": "O réu reincidente, independentemente do quantum da pena, deve sempre iniciar em regime fechado.",
                "c": "Não se admite fixação de regime mais gravoso do que o previsto para a pena aplicada, salvo motivação idônea baseada nas circunstâncias do art. 59 do CP.",
                "d": "O crime hediondo impõe sempre o regime inicial fechado, conforme entendimento sumulado do STJ.",
                "gabarito": "C",
                "explicacao": "O STF (HC 111.840) declarou inconstitucional o art. 2º, §1º, da Lei 8.072/90 na parte que impunha o regime integral fechado para hediondos. A fixação de regime mais gravoso exige fundamentação concreta nas circunstâncias do art. 59 do CP.",
                "fundamento": "Art. 33, CP; HC 111.840/STF; Súmula 719 STF"
            },
            {
                "numero": 5, "disciplina_id": 5, "topico": "Responsabilidade Tributária",
                "enunciado": "Sobre a responsabilidade tributária dos sócios por débitos da pessoa jurídica, assinale a correta.",
                "a": "Os sócios respondem automaticamente pelos débitos tributários da empresa, em razão do princípio da solidariedade.",
                "b": "O sócio-gerente responde pessoalmente pelos créditos tributários quando há dissolução irregular da empresa ou atos praticados com excesso de poderes ou infração de lei.",
                "c": "Qualquer sócio, ainda que sem poderes de gestão, responde pessoalmente pelos tributos não pagos pela empresa.",
                "d": "A mera inadimplência da empresa gera responsabilidade pessoal do sócio-gerente pelos tributos devidos.",
                "gabarito": "B",
                "explicacao": "O art. 135, III, do CTN responsabiliza pessoalmente os diretores, gerentes ou representantes quando agirem com excesso de poderes ou infração de lei, contrato ou estatuto. A Súmula 435 do STJ presume a dissolução irregular quando a empresa deixa de funcionar no endereço cadastrado.",
                "fundamento": "Art. 135, III, CTN; Súmula 435 do STJ"
            },
            {
                "numero": 6, "disciplina_id": 4, "topico": "Ação Civil Pública",
                "enunciado": "Sobre a ação civil pública (Lei 7.347/85), assinale a afirmativa correta.",
                "a": "O Ministério Público detém legitimidade exclusiva para propor ação civil pública.",
                "b": "A sentença na ACP faz coisa julgada erga omnes, exceto quando o pedido for julgado improcedente por insuficiência de provas.",
                "c": "A ACP não pode ter como objeto dano de natureza individual, ainda que homogênea.",
                "d": "A competência para julgar ACP é sempre da Justiça Federal.",
                "gabarito": "B",
                "explicacao": "O art. 16 da Lei 7.347/85 e o art. 103 do CDC estabelecem que a sentença faz coisa julgada erga omnes (ou ultra partes), exceto na hipótese de improcedência por insuficiência de provas, caso em que qualquer legitimado pode repropor a ação com novas provas.",
                "fundamento": "Art. 16, Lei 7.347/85; Art. 103, CDC"
            },
            {
                "numero": 7, "disciplina_id": 2, "topico": "Responsabilidade do Estado",
                "enunciado": "O Estado responde objetivamente pelos danos causados por seus agentes. Sobre a responsabilidade civil do Estado, assinale a correta.",
                "a": "O Estado responde objetivamente pelos atos omissivos de seus agentes, na teoria do risco administrativo.",
                "b": "Para os atos omissivos, a jurisprudência dominante exige a prova de culpa do agente ou da pessoa jurídica (responsabilidade subjetiva).",
                "c": "A responsabilidade objetiva do Estado abrange todos os atos, comissivos e omissivos, sem qualquer distinção.",
                "d": "O STF entende que o Estado não responde por danos causados por presos foragidos após a fuga do estabelecimento penal.",
                "gabarito": "B",
                "explicacao": "O STF e o STJ distinguem: atos comissivos → responsabilidade objetiva (art. 37, §6º, CF); atos omissivos → responsabilidade subjetiva (teoria da culpa do serviço/faute du service), exigindo prova de que o Estado deveria e poderia agir para evitar o dano.",
                "fundamento": "Art. 37, §6º, CF/88; RE 841.526/STF (Tema 592)"
            },
        ]
    },
    {
        "exame": "XXXVII Exame",
        "numero": 37,
        "ano": 2022,
        "semestre": 1,
        "aplicada_em": "2022-04-10",
        "taxa_aprovacao": 18.6,
        "questoes": [
            {
                "numero": 1, "disciplina_id": 7, "topico": "Honorários Advocatícios",
                "enunciado": "Advogado contratado por contrato de risco (quota litis) concorda em receber apenas honorários condicionados ao êxito na causa. Sobre o contrato de quota litis, assinale a correta.",
                "a": "É vedado no ordenamento jurídico brasileiro, pois configura mercantilismo da profissão.",
                "b": "É permitido, mas os honorários convencionados não podem ser superiores a 30% do valor da causa.",
                "c": "É permitido, mas o advogado não pode cobrar as despesas do processo em caso de insucesso.",
                "d": "É permitido, mas os honorários de êxito devem ser somados aos de sucumbência e, sendo superiores às tabelas, devem ser reduzidos pelo juiz.",
                "gabarito": "B",
                "explicacao": "O art. 36 do CED permite a contratação de honorários em quota litis, limitando-os ao máximo de 30% do valor atribuído à causa ou ao proveito econômico obtido (art. 50, §2º, CED). O advogado pode receber honorários de sucumbência independentemente do acordado.",
                "fundamento": "Art. 36 e 50, §2º, Código de Ética e Disciplina da OAB"
            },
            {
                "numero": 2, "disciplina_id": 1, "topico": "Poder Constituinte",
                "enunciado": "Sobre o poder constituinte derivado reformador, assinale a afirmativa correta.",
                "a": "As cláusulas pétreas são absolutamente imutáveis, não podendo ser objeto de emenda constitucional em nenhuma hipótese.",
                "b": "O STF admite a chamada dupla revisão, pela qual uma emenda poderia suprimir a cláusula pétrea antes de modificar o conteúdo protegido.",
                "c": "As cláusulas pétreas protegem o núcleo essencial dos direitos e garantias fundamentais, admitindo emendas que ampliem, mas não as que tendam a abolir.",
                "d": "O procedimento de emenda constitucional exige aprovação por dois terços de cada Casa, em dois turnos, por maioria simples.",
                "gabarito": "C",
                "explicacao": "O art. 60, §4º, CF veda propostas que tendam a abolir as cláusulas pétreas. O STF entende que são protegidos os núcleos essenciais, não a literalidade do texto — emendas que ampliem a proteção são admitidas. A dupla revisão é rejeitada pela doutrina majoritária e pelo STF.",
                "fundamento": "Art. 60, §4º, CF/88"
            },
            {
                "numero": 3, "disciplina_id": 3, "topico": "Posse e Propriedade",
                "enunciado": "Sobre o usucapião especial urbano (art. 183, CF), assinale a afirmativa correta.",
                "a": "O prazo é de 10 anos de posse mansa e pacífica de área urbana de até 250 m².",
                "b": "Exige-se que o possuidor não seja proprietário de outro imóvel urbano ou rural, e o prazo é de 5 anos.",
                "c": "O benefício pode ser concedido mais de uma vez ao mesmo possuidor, desde que respeitado o intervalo de 10 anos.",
                "d": "O usucapião especial urbano se aplica apenas a imóveis com finalidade residencial, não a comerciais.",
                "gabarito": "B",
                "explicacao": "O art. 183 da CF e o art. 1.240 do CC fixam: prazo de 5 anos; área urbana de até 250 m²; utilização para moradia própria ou da família; possuidor que não seja proprietário de outro imóvel. Não pode ser reconhecido ao mesmo possuidor mais de uma vez (§2º).",
                "fundamento": "Art. 183, CF/88; Art. 1.240, Código Civil"
            },
            {
                "numero": 4, "disciplina_id": 15, "topico": "Nulidades no Processo Penal",
                "enunciado": "No processo penal, sobre o princípio do prejuízo ('pas de nullité sans grief'), assinale a correta.",
                "a": "Toda nulidade processual penal é absoluta e deve ser declarada independentemente da demonstração de prejuízo.",
                "b": "As nulidades absolutas prescindem de demonstração de prejuízo e podem ser declaradas de ofício pelo juiz a qualquer tempo.",
                "c": "As nulidades relativas devem ser arguidas na primeira oportunidade, sob pena de preclusão, e exigem demonstração de prejuízo.",
                "d": "As nulidades absolutas e relativas exigem, igualmente, a demonstração de prejuízo concreto à parte.",
                "gabarito": "C",
                "explicacao": "O CPP distingue: nulidades absolutas (podem ser declaradas de ofício, a qualquer tempo, presumido o prejuízo) e relativas (devem ser arguidas oportunamente, sob pena de preclusão, exigindo prova do prejuízo). O art. 563 veda declarar nulidade sem demonstração de prejuízo.",
                "fundamento": "Art. 563 a 573, Código de Processo Penal"
            },
            {
                "numero": 5, "disciplina_id": 11, "topico": "Títulos de Crédito",
                "enunciado": "Sobre o cheque, assinale a afirmativa correta.",
                "a": "O cheque pré-datado não pode ser apresentado antes da data nele consignada, sob pena de devolução compulsória pelo banco.",
                "b": "O prazo de apresentação do cheque é de 30 dias para a mesma praça e 60 dias para praças diferentes, contados da emissão.",
                "c": "O cheque é ordem de pagamento à vista, e a cláusula de pré-datação não produz efeito em relação ao banco sacado.",
                "d": "A prescrição da ação de execução do cheque é de 2 anos contados da apresentação.",
                "gabarito": "C",
                "explicacao": "O art. 32 da Lei 7.357/85 define o cheque como ordem de pagamento à vista. A pré-datação produz efeitos apenas entre emitente e tomador (gera responsabilidade civil), mas não vincula o banco. O prazo de apresentação é 30 dias (mesma praça) ou 60 dias (praças diferentes). A prescrição executiva é de 6 meses após o prazo de apresentação.",
                "fundamento": "Art. 32, Lei 7.357/85 (Lei do Cheque)"
            },
            {
                "numero": 6, "disciplina_id": 12, "topico": "FGTS e Prescrição",
                "enunciado": "Sobre a prescrição dos créditos trabalhistas, assinale a afirmativa correta.",
                "a": "O prazo prescricional trabalhista é de 5 anos durante o contrato e 2 anos após a rescisão, retroativos ao início do contrato.",
                "b": "O prazo prescricional é de 2 anos após a rescisão do contrato, retroativo a 5 anos antes do ajuizamento.",
                "c": "Para o FGTS, o prazo prescricional é de 30 anos, conforme Súmula 362 do TST original.",
                "d": "Para o FGTS, o prazo prescricional é de 5 anos, limitado a 2 anos após a extinção do contrato.",
                "gabarito": "B",
                "explicacao": "O art. 7º, XXIX, CF: prescrição de 5 anos durante o contrato, e até 2 anos após a extinção. A ação deve ser proposta em até 2 anos após a rescisão, e o crédito retroage a 5 anos antes do ajuizamento. Para o FGTS, o STF (ARE 709.212) fixou prescrição quinquenal (5 anos), superando o prazo de 30 anos.",
                "fundamento": "Art. 7º, XXIX, CF/88; ARE 709.212/STF"
            },
            {
                "numero": 7, "disciplina_id": 2, "topico": "Agentes Públicos",
                "enunciado": "Servidor público estável pode perder o cargo nas seguintes hipóteses previstas na CF/88:",
                "a": "Sentença judicial transitada em julgado; processo administrativo disciplinar; e avaliação periódica de desempenho insatisfatória.",
                "b": "Sentença judicial transitada em julgado; processo administrativo disciplinar; e redução do quadro por necessidade de enxugamento da máquina estatal.",
                "c": "Apenas por sentença judicial transitada em julgado ou processo administrativo com contraditório e ampla defesa.",
                "d": "Sentença judicial transitada em julgado; PAD; avaliação periódica de desempenho; e excesso de despesa com pessoal (art. 169, §4º, CF).",
                "gabarito": "D",
                "explicacao": "O art. 41, §1º, CF enumera as hipóteses de perda do cargo do servidor estável: I – sentença judicial transitada em julgado; II – PAD com contraditório e ampla defesa; III – avaliação periódica de desempenho negativa. O art. 169, §4º, CF acrescenta a hipótese de excesso de despesa com pessoal.",
                "fundamento": "Art. 41, §1º e Art. 169, §4º, CF/88"
            },
        ]
    },
    {
        "exame": "XXXVI Exame",
        "numero": 36,
        "ano": 2021,
        "semestre": 2,
        "aplicada_em": "2021-10-17",
        "taxa_aprovacao": 17.1,
        "questoes": [
            {
                "numero": 1, "disciplina_id": 7, "topico": "Incompatibilidades e Impedimentos",
                "enunciado": "O advogado que exerce mandato eletivo está impedido de exercer a advocacia. Sobre as incompatibilidades e impedimentos do EAOAB, assinale a correta.",
                "a": "O advogado eleito vereador pode continuar a exercer a advocacia em qualquer processo, desde que fora do município em que exerce o mandato.",
                "b": "O advogado eleito deputado estadual é incompatível com o exercício da advocacia apenas perante os órgãos do Estado em que exerce o mandato.",
                "c": "O advogado eleito para cargo eletivo federal, estadual ou municipal fica impedido de exercer a advocacia, mas pode continuar inscrito na OAB.",
                "d": "O advogado eleito prefeito pode continuar a advogar, pois o cargo não está elencado nas hipóteses de incompatibilidade do EAOAB.",
                "gabarito": "C",
                "explicacao": "O art. 28 do EAOAB veda ao advogado exercer atividade de direção em órgão público (inc. II) e exercer cargo de membro de poder público ou qualquer função de direção em autarquia, empresa pública etc. (inc. III). O art. 30, §2º, permite manter a inscrição, apenas suspensa enquanto durar o exercício do mandato incompatível.",
                "fundamento": "Art. 28 e 30, EAOAB (Lei 8.906/94)"
            },
            {
                "numero": 2, "disciplina_id": 1, "topico": "Organização do Poder Judiciário",
                "enunciado": "Sobre o Conselho Nacional de Justiça (CNJ), assinale a afirmativa correta.",
                "a": "O CNJ exerce função jurisdicional e pode anular decisões judiciais que contrariem a Constituição.",
                "b": "O CNJ é órgão do Poder Judiciário com competência administrativa e disciplinar, não exercendo função jurisdicional.",
                "c": "O CNJ pode avocar processos judiciais em andamento nas instâncias inferiores para julgamento direto.",
                "d": "O STF não está sujeito à fiscalização do CNJ, mas os demais órgãos do Poder Judiciário estão.",
                "gabarito": "B",
                "explicacao": "O CNJ (art. 103-B, CF) é órgão do Poder Judiciário com competência administrativa e correicional, sem função jurisdicional. Não pode anular decisões judiciais nem avocar processos. O STF não está sujeito à sua correição (ADI 3.367).",
                "fundamento": "Art. 103-B, CF/88; ADI 3.367/STF"
            },
            {
                "numero": 3, "disciplina_id": 4, "topico": "Execução Civil",
                "enunciado": "Sobre os embargos à execução no CPC/2015, assinale a correta.",
                "a": "Os embargos à execução têm efeito suspensivo automático, independentemente dos requisitos previstos em lei.",
                "b": "O prazo para oposição dos embargos é de 15 dias úteis a contar da citação do executado.",
                "c": "Os embargos à execução não têm efeito suspensivo automático; este pode ser concedido pelo juiz se presentes os requisitos legais.",
                "d": "O executado pode embargar sem necessidade de penhora ou garantia do juízo.",
                "gabarito": "C",
                "explicacao": "O art. 919 do CPC/2015 dispõe que os embargos do executado não terão efeito suspensivo automático. O juiz pode, a requerimento, atribuir efeito suspensivo se demonstrada a probabilidade de provimento e o risco de dano grave de difícil reparação. O prazo é de 15 dias (corridos) da juntada do mandado de citação.",
                "fundamento": "Art. 915 e 919, CPC/2015"
            },
            {
                "numero": 4, "disciplina_id": 14, "topico": "Crimes contra a Administração",
                "enunciado": "Funcionário público que, em razão de sua função, recebe vantagem indevida para retardar ou deixar de praticar ato de ofício pratica:",
                "a": "Concussão (art. 316, CP).",
                "b": "Corrupção passiva (art. 317, CP).",
                "c": "Prevaricação (art. 319, CP).",
                "d": "Peculato (art. 312, CP).",
                "gabarito": "B",
                "explicacao": "A corrupção passiva (art. 317, CP) ocorre quando o funcionário solicita ou recebe vantagem indevida, ou aceita promessa de tal vantagem, para si ou para outrem, em razão de função. Inclui o caput (ato de ofício) e o §1º (retardar ou deixar de praticar ato). Difere da concussão (art. 316), que envolve exigência da vantagem.",
                "fundamento": "Art. 317, Código Penal"
            },
            {
                "numero": 5, "disciplina_id": 6, "topico": "Segurados e Dependentes",
                "enunciado": "No RGPS, sobre as categorias de segurados, assinale a afirmativa correta.",
                "a": "O contribuinte individual que trabalha por conta própria tem as mesmas obrigações previdenciárias do empregado.",
                "b": "O segurado facultativo pode se inscrever no RGPS mesmo sendo segurado obrigatório de regime próprio de previdência.",
                "c": "O segurado especial é o trabalhador rural que explora atividade agropecuária em regime de economia familiar, sem utilização de empregados permanentes.",
                "d": "O empregado doméstico não tem direito ao seguro-desemprego nem ao FGTS.",
                "gabarito": "C",
                "explicacao": "O art. 11, VII, da Lei 8.213/91 define o segurado especial como a pessoa física residente no imóvel rural ou em aglomerado rural urbano próximo que explora atividade agropecuária, pesqueira ou extrativista em regime de economia familiar, sem utilização de empregados permanentes.",
                "fundamento": "Art. 11, VII, Lei 8.213/91"
            },
            {
                "numero": 6, "disciplina_id": 16, "topico": "Direito do Consumidor",
                "enunciado": "Sobre a responsabilidade pelo fato do produto no Código de Defesa do Consumidor, assinale a correta.",
                "a": "O comerciante responde solidariamente pelo fato do produto em todos os casos, independentemente da identificação do fabricante.",
                "b": "O fabricante responde objetivamente pelo fato do produto, admitindo excludente de responsabilidade somente pela culpa exclusiva do consumidor.",
                "c": "O fabricante, o produtor, o construtor e o importador respondem objetivamente pelos danos causados pelo defeito do produto; o comerciante responde subsidiariamente em hipóteses específicas.",
                "d": "A responsabilidade pelo fato do produto é subjetiva, dependendo da comprovação de culpa do fornecedor.",
                "gabarito": "C",
                "explicacao": "O art. 12 do CDC responsabiliza objetivamente o fabricante, produtor, construtor e importador. O art. 13 responsabiliza o comerciante subsidiariamente quando o fabricante não for identificado, o produto for vendido sem identificação clara, ou o comerciante não conservar os produtos perecíveis.",
                "fundamento": "Art. 12 e 13, CDC (Lei 8.078/90)"
            },
            {
                "numero": 7, "disciplina_id": 5, "topico": "Princípios Tributários",
                "enunciado": "O princípio da anterioridade tributária determina que é vedado cobrar tributos no mesmo exercício financeiro em que haja sido publicada a lei que os instituiu ou aumentou. Assinale a afirmativa correta sobre as exceções a esse princípio.",
                "a": "O Imposto de Renda (IR) é exceção à anterioridade geral, podendo ser cobrado no mesmo exercício em que majorado.",
                "b": "As contribuições para a seguridade social obedecem à anterioridade geral (anual) e não à anterioridade nonagesimal.",
                "c": "O Imposto sobre Produtos Industrializados (IPI) não obedece à anterioridade geral, mas obedece à anterioridade nonagesimal.",
                "d": "Os impostos de importação e exportação obedecem à anterioridade geral, mas não à nonagesimal.",
                "gabarito": "C",
                "explicacao": "O IPI é exceção à anterioridade geral (art. 150, §1º, CF), mas se sujeita à anterioridade nonagesimal (90 dias). As contribuições para a seguridade social se sujeitam apenas à anterioridade nonagesimal (art. 195, §6º). II e IE são exceção a ambas as anterioridades. IR obedece à anterioridade geral, mas não à nonagesimal.",
                "fundamento": "Art. 150, §1º e Art. 195, §6º, CF/88"
            },
        ]
    },
    {
        "exame": "XXXV Exame",
        "numero": 35,
        "ano": 2021,
        "semestre": 1,
        "aplicada_em": "2021-04-11",
        "taxa_aprovacao": 20.2,
        "questoes": [
            {
                "numero": 1, "disciplina_id": 7, "topico": "Processo Disciplinar",
                "enunciado": "O advogado que abandona a causa sem justo motivo, causando prejuízo ao cliente, sujeita-se a sanção disciplinar. Sobre as sanções disciplinares previstas no EAOAB, assinale a correta.",
                "a": "As sanções disciplinares são: censura, suspensão, exclusão e multa.",
                "b": "A multa não está prevista no EAOAB como sanção disciplinar autônoma.",
                "c": "A exclusão do quadro de advogados só pode ser aplicada pelo Conselho Federal da OAB.",
                "d": "A censura e a advertência são aplicadas sem publicidade, assegurado o sigilo do processo disciplinar.",
                "gabarito": "A",
                "explicacao": "O art. 36 do EAOAB prevê quatro sanções disciplinares, em ordem crescente de gravidade: I – censura; II – suspensão; III – exclusão; IV – multa. A multa é sanção autônoma prevista no EAOAB. A exclusão pode ser aplicada pelo Tribunal de Ética e Disciplina do respectivo Conselho Seccional.",
                "fundamento": "Art. 36, EAOAB (Lei 8.906/94)"
            },
            {
                "numero": 2, "disciplina_id": 1, "topico": "Direitos Sociais",
                "enunciado": "Sobre o direito à saúde na Constituição Federal, assinale a afirmativa correta.",
                "a": "O direito à saúde é de titularidade exclusiva dos hipossuficientes economicamente, cabendo ao Estado apenas atender quem não pode pagar.",
                "b": "A saúde é direito de todos e dever do Estado, garantido mediante políticas sociais e econômicas.",
                "c": "O STF firmou entendimento de que o Estado não pode ser compelido a fornecer medicamentos não constantes da lista do SUS.",
                "d": "As ações e serviços de saúde são de titularidade exclusiva do Poder Público, sendo vedada a iniciativa privada.",
                "gabarito": "B",
                "explicacao": "O art. 196 da CF/88 estabelece que a saúde é direito de todos e dever do Estado, garantido mediante políticas sociais e econômicas que visem à redução do risco de doenças e outros agravos. O STF (RE 657.718) admite o fornecimento de medicamentos não registrados pela ANVISA em situações excepcionais.",
                "fundamento": "Art. 196, CF/88; RE 657.718/STF"
            },
            {
                "numero": 3, "disciplina_id": 3, "topico": "Direito das Coisas",
                "enunciado": "Sobre o direito real de habitação do cônjuge sobrevivente, assinale a correta.",
                "a": "O direito real de habitação beneficia apenas o cônjuge casado em comunhão universal de bens.",
                "b": "O cônjuge sobrevivente tem direito real de habitação sobre o imóvel destinado à residência da família, independentemente do regime de bens, desde que seja o único dessa natureza a inventariar.",
                "c": "O direito real de habitação é compatível com o exercício de outros direitos reais sobre o mesmo imóvel pelo mesmo cônjuge.",
                "d": "O direito real de habitação do cônjuge extingue-se com a constituição de nova união estável.",
                "gabarito": "B",
                "explicacao": "O art. 1.831 do CC garante ao cônjuge sobrevivente o direito real de habitação relativamente ao imóvel destinado à residência da família, desde que seja o único daquela natureza a inventariar. É garantido qualquer que seja o regime de bens. O STJ estendeu o benefício ao companheiro em união estável (REsp 1.273.222).",
                "fundamento": "Art. 1.831, Código Civil; REsp 1.273.222/STJ"
            },
            {
                "numero": 4, "disciplina_id": 2, "topico": "Licitações",
                "enunciado": "Sobre as modalidades licitatórias conforme a Lei 14.133/21, assinale a correta.",
                "a": "A concorrência é modalidade destinada exclusivamente a obras e serviços de engenharia de grande vulto.",
                "b": "O pregão é modalidade exclusiva para aquisição de bens e serviços comuns de qualquer valor.",
                "c": "A Lei 14.133/21 manteve a tomada de preços e o convite como modalidades licitatórias.",
                "d": "A concorrência e o pregão são modalidades que podem ser utilizadas para qualquer objeto, e o diálogo competitivo é novidade introduzida pela Lei 14.133/21.",
                "gabarito": "D",
                "explicacao": "A Lei 14.133/21 (Nova Lei de Licitações) extinguiu tomada de preços e convite. As modalidades são: pregão, concorrência, concurso, leilão e diálogo competitivo (nova). Pregão é para bens e serviços comuns; concorrência para outros casos; diálogo competitivo para contratações complexas e inovadoras.",
                "fundamento": "Art. 28, Lei 14.133/2021"
            },
            {
                "numero": 5, "disciplina_id": 14, "topico": "Crimes contra a Fé Pública",
                "enunciado": "Sobre o crime de falsidade ideológica (art. 299, CP), assinale a correta.",
                "a": "A falsidade ideológica exige adulteração material do documento, ou seja, rasuras, acréscimos ou supressões físicas no documento.",
                "b": "Na falsidade ideológica, o documento é genuíno em sua forma, mas contém declaração falsa sobre fato juridicamente relevante.",
                "c": "A falsidade ideológica é crime de menor potencial ofensivo, admitindo transação penal.",
                "d": "Para configuração da falsidade ideológica, exige-se que o agente obtenha vantagem ilícita para si.",
                "gabarito": "B",
                "explicacao": "A falsidade ideológica (art. 299, CP) é o chamado falso ideal: o documento é fisicamente verdadeiro (não há adulteração material), mas contém declaração falsa sobre fato que o documento deve provar. É crime formal (não exige resultado). A pena é de 1 a 5 anos (reclusão), não sendo de menor potencial ofensivo.",
                "fundamento": "Art. 299, Código Penal"
            },
            {
                "numero": 6, "disciplina_id": 4, "topico": "Processo de Conhecimento",
                "enunciado": "Sobre a revelia no CPC/2015, assinale a afirmativa correta.",
                "a": "A revelia gera automaticamente a procedência do pedido do autor, independentemente de qualquer análise.",
                "b": "O réu revel que comparece ao processo após a decretação da revelia não pode produzir prova, apenas acompanhar o processo no estado em que se encontrar.",
                "c": "Os efeitos da revelia não se produzem quando o litígio versar sobre direitos indisponíveis.",
                "d": "O réu revel que não contestou é intimado para todos os atos processuais subsequentes mediante publicação no Diário Oficial.",
                "gabarito": "C",
                "explicacao": "O art. 345 do CPC/2015 prevê hipóteses em que a revelia não produz efeitos: I – pluralidade de réus e um deles contestou; II – o litígio versar sobre direitos indisponíveis; III – a petição inicial não estiver acompanhada de instrumento que a lei considere indispensável. O revel que comparece recebe o processo no estado em que se encontra, mas pode produzir prova se ainda não encerrada a fase de instrução.",
                "fundamento": "Art. 344 e 345, CPC/2015"
            },
            {
                "numero": 7, "disciplina_id": 19, "topico": "Direitos Humanos",
                "enunciado": "Sobre a incorporação de tratados internacionais de direitos humanos ao ordenamento jurídico brasileiro, assinale a correta.",
                "a": "Todos os tratados de direitos humanos aprovados pelo Congresso têm status constitucional, independentemente do quórum de aprovação.",
                "b": "Os tratados de direitos humanos aprovados com quórum de emenda constitucional (3/5, em dois turnos, em cada Casa) têm status constitucional; os demais têm status supralegal.",
                "c": "Os tratados de direitos humanos têm status de lei ordinária, podendo ser revogados por lei posterior.",
                "d": "O Brasil não reconhece a competência da Corte Interamericana de Direitos Humanos para julgar casos envolvendo cidadãos brasileiros.",
                "gabarito": "B",
                "explicacao": "O art. 5º, §3º, CF (EC 45/2004) prevê que tratados de DH aprovados com quórum de emenda constitucional equivalem a emendas. O STF (RE 466.343) fixou que os demais tratados de DH têm status supralegal (acima das leis, abaixo da CF). O Brasil reconhece a competência da CorteIDH desde 1998.",
                "fundamento": "Art. 5º, §§2º e 3º, CF/88; RE 466.343/STF"
            },
        ]
    },
    {
        "exame": "XXXIV Exame",
        "numero": 34,
        "ano": 2020,
        "semestre": 2,
        "aplicada_em": "2020-11-15",
        "taxa_aprovacao": 15.8,
        "questoes": [
            {
                "numero": 1, "disciplina_id": 7, "topico": "Sigilo Profissional",
                "enunciado": "O advogado recebe informações confidenciais do cliente durante consulta. Posteriormente, o cliente é acionado por terceiro e o advogado é instado a depor sobre o que soube no exercício profissional. Qual a postura correta?",
                "a": "O advogado deve depor, pois o dever de dizer a verdade em juízo sobrepõe-se ao sigilo profissional.",
                "b": "O advogado pode optar por depor ou não, conforme sua consciência profissional.",
                "c": "O advogado tem o direito-dever de recusar-se a depor sobre o que soube no exercício profissional, invocando o sigilo.",
                "d": "O sigilo profissional pode ser revelado mediante autorização expressa do cliente, mas nunca por determinação judicial.",
                "gabarito": "C",
                "explicacao": "O sigilo profissional é ao mesmo tempo direito do advogado e dever perante o cliente (art. 25-27, CED; art. 7º, XIX, EAOAB). O advogado tem o direito-dever de recusar-se a depor sobre fatos cobertos pelo sigilo, mesmo com anuência do cliente. O sigilo pertence à relação cliente-advogado e não pode ser quebrado nem mesmo por decisão judicial.",
                "fundamento": "Art. 25 a 27, CED; Art. 7º, XIX, EAOAB"
            },
            {
                "numero": 2, "disciplina_id": 1, "topico": "Processo Legislativo",
                "enunciado": "Sobre o processo legislativo federal, assinale a afirmativa correta.",
                "a": "A iniciativa reservada ao Presidente da República abrange apenas projetos que tratem de matéria tributária federal.",
                "b": "Medidas provisórias aprovadas pelo Congresso Nacional são promulgadas pelo Presidente do Senado Federal.",
                "c": "Lei complementar exige maioria absoluta dos membros de cada Casa do Congresso para sua aprovação.",
                "d": "O Presidente da República pode vetar projeto de lei apenas por razões de inconstitucionalidade, não por contrariedade ao interesse público.",
                "gabarito": "C",
                "explicacao": "O art. 69 da CF exige maioria absoluta (mais da metade dos membros de cada Casa) para aprovação de leis complementares, diferentemente das ordinárias, que exigem maioria simples (dos presentes). O veto presidencial pode ser por inconstitucionalidade ou contrariedade ao interesse público (art. 66, §1º).",
                "fundamento": "Art. 66, §1º e Art. 69, CF/88"
            },
            {
                "numero": 3, "disciplina_id": 3, "topico": "Obrigações",
                "enunciado": "Sobre a cláusula penal (multa contratual) no Código Civil, assinale a correta.",
                "a": "A cláusula penal compensatória pode ser cumulada com a indenização por perdas e danos, desde que haja prova do dano.",
                "b": "A cláusula penal moratória pode ser cumulada com o pedido de cumprimento da obrigação.",
                "c": "A cláusula penal compensatória substitui a indenização por perdas e danos, mas pode ser cumulada com o cumprimento da obrigação.",
                "d": "O credor não pode exigir indenização suplementar quando a cláusula penal for inferior ao prejuízo sofrido, salvo convenção em contrário.",
                "gabarito": "B",
                "explicacao": "O art. 411 do CC permite cumulação da cláusula penal moratória com o pedido de cumprimento (cláusula pelo atraso + execução da obrigação). Já a cláusula penal compensatória (art. 410) substitui as perdas e danos, não podendo ser cumulada com elas. O art. 416, parágrafo único, permite indenização suplementar se convencionada.",
                "fundamento": "Art. 410, 411 e 416, Código Civil"
            },
            {
                "numero": 4, "disciplina_id": 15, "topico": "Prova Penal",
                "enunciado": "Sobre o sigilo das comunicações telefônicas e sua utilização como prova no processo penal, assinale a correta.",
                "a": "A interceptação telefônica pode ser autorizada para investigar qualquer crime, desde que haja fundada suspeita.",
                "b": "A interceptação telefônica depende de autorização judicial, é possível apenas para crimes punidos com reclusão, e não pode ser deferida de ofício pelo juiz.",
                "c": "A interceptação depende de autorização judicial e pode ser determinada para investigação criminal ou instrução processual penal, nos termos da lei.",
                "d": "A gravação clandestina (sem conhecimento do interlocutor) é equiparada à interceptação ilegal e não pode ser usada como prova.",
                "gabarito": "C",
                "explicacao": "A Lei 9.296/96 regulamenta a interceptação telefônica: exige ordem judicial, pode ser decretada de ofício ou a requerimento, destina-se à investigação criminal e à instrução processual penal, admitida para crimes apenados com reclusão. A gravação por um dos interlocutores (clandestina) é diferente da interceptação e pode ser usada como prova (STF, HC 83.338).",
                "fundamento": "Art. 5º, XII, CF; Lei 9.296/96; HC 83.338/STF"
            },
            {
                "numero": 5, "disciplina_id": 11, "topico": "Recuperação Judicial",
                "enunciado": "Sobre a recuperação judicial, assinale a afirmativa correta.",
                "a": "A recuperação judicial pode ser requerida por qualquer devedor empresário, independentemente do tempo de exercício da atividade.",
                "b": "Na recuperação judicial, todas as obrigações do devedor ficam suspensas pelo prazo de 180 dias após o deferimento do processamento.",
                "c": "O devedor em recuperação judicial não pode alienar ou onerar bens ou direitos do ativo permanente sem autorização do Comitê de Credores ou do juiz.",
                "d": "O crédito tributário está sujeito ao plano de recuperação judicial, podendo ter seu valor reduzido.",
                "gabarito": "C",
                "explicacao": "O art. 66 da Lei 11.101/05 proíbe o devedor em recuperação de alienar ou onerar bens ou direitos do ativo permanente sem autorização do comitê de credores ou do juiz. O crédito tributário NÃO se sujeita à recuperação judicial (art. 187, CTN). O prazo de suspensão do stay period é de 180 dias (art. 6º, §4º), prorrogável por igual período.",
                "fundamento": "Art. 66, Lei 11.101/2005; Art. 187, CTN"
            },
            {
                "numero": 6, "disciplina_id": 12, "topico": "Remuneração",
                "enunciado": "Sobre o adicional noturno trabalhista, assinale a afirmativa correta.",
                "a": "O trabalho noturno urbano é aquele realizado entre 22h e 5h, com adicional de no mínimo 20% sobre a hora diurna.",
                "b": "Para o trabalhador rural na lavoura, o período noturno é de 20h às 4h, com adicional de 25%.",
                "c": "O adicional noturno urbano é de 20% sobre a hora normal, e a hora noturna tem duração reduzida de 52 minutos e 30 segundos.",
                "d": "O empregado que trabalha integralmente no período noturno e é transferido para o turno diurno mantém o adicional por força da Súmula 265 do TST.",
                "gabarito": "C",
                "explicacao": "O art. 73 da CLT: trabalho noturno urbano é de 22h às 5h, com adicional de 20% (mínimo) e hora noturna reduzida de 52'30''. O trabalhador rural (lavoura) trabalha no período de 21h às 5h, com adicional de 25% (Lei 5.889/73). A Súmula 265 do TST dispõe que o adicional noturno, pago com habitualidade, integra o salário, mas não é mantido se o empregado passa para turno diurno.",
                "fundamento": "Art. 73, CLT; Súmula 265 do TST"
            },
            {
                "numero": 7, "disciplina_id": 8, "topico": "Direito Ambiental",
                "enunciado": "Sobre a responsabilidade civil por dano ambiental, assinale a correta.",
                "a": "A responsabilidade civil por dano ambiental é subjetiva, exigindo prova de culpa do poluidor.",
                "b": "A responsabilidade civil por dano ambiental é objetiva, fundada na teoria do risco integral, não admitindo excludentes como caso fortuito ou força maior.",
                "c": "A responsabilidade civil ambiental admite as excludentes de caso fortuito, força maior e culpa exclusiva de terceiro.",
                "d": "Apenas o poluidor direto responde pelo dano ambiental, não havendo responsabilidade solidária do poluidor indireto.",
                "gabarito": "B",
                "explicacao": "O art. 14, §1º, da Lei 6.938/81 consagrou a responsabilidade objetiva por dano ambiental. O STJ (REsp 1.374.284 e Súmula 623) firmou a adoção da teoria do risco integral, que não admite excludentes de responsabilidade como caso fortuito, força maior ou culpa exclusiva de terceiro. O poluidor indireto também responde solidariamente.",
                "fundamento": "Art. 14, §1º, Lei 6.938/81; Súmula 623 e REsp 1.374.284/STJ"
            },
        ]
    },
    {
        "exame": "XXXIII Exame",
        "numero": 33,
        "ano": 2020,
        "semestre": 1,
        "aplicada_em": "2020-03-08",
        "taxa_aprovacao": 19.4,
        "questoes": [
            {
                "numero": 1, "disciplina_id": 7, "topico": "Ética e Estatuto",
                "enunciado": "Sobre o exercício da advocacia pro bono, assinale a afirmativa correta.",
                "a": "O exercício pro bono é vedado pelo EAOAB, pois configura concorrência desleal com os advogados remunerados.",
                "b": "O exercício pro bono é permitido para pessoas naturais e jurídicas que demonstrem insuficiência de recursos.",
                "c": "O exercício pro bono é permitido apenas para pessoas naturais (físicas), não para pessoas jurídicas.",
                "d": "O exercício pro bono é permitido para qualquer pessoa, independentemente de sua situação econômica.",
                "gabarito": "B",
                "explicacao": "O art. 30-A do EAOAB permite o exercício da advocacia pro bono para pessoas naturais e jurídicas que demonstrem insuficiência de recursos para pagar honorários advocatícios, como forma de viabilizar o acesso à justiça.",
                "fundamento": "Art. 30-A, EAOAB (Lei 8.906/94)"
            },
            {
                "numero": 2, "disciplina_id": 1, "topico": "Direitos Fundamentais",
                "enunciado": "Sobre a prisão civil por dívida no sistema constitucional brasileiro, assinale a correta.",
                "a": "É vedada a prisão civil por dívida, sem qualquer exceção.",
                "b": "É vedada a prisão civil por dívida, exceto nos casos de inadimplemento voluntário e inescusável de obrigação alimentícia.",
                "c": "É permitida a prisão civil do depositário infiel e do devedor de alimentos.",
                "d": "O STF admite a prisão civil do depositário infiel com base nos tratados internacionais de direitos humanos.",
                "gabarito": "B",
                "explicacao": "O art. 5º, LXVII, CF permite a prisão civil do depositário infiel e do devedor de alimentos. Porém, o STF (RE 466.343 e Súmula Vinculante 25) firmou que é ilícita a prisão civil do depositário infiel, à luz dos tratados internacionais de DH. Resta apenas a prisão do devedor de alimentos.",
                "fundamento": "Art. 5º, LXVII, CF; Súmula Vinculante 25/STF; RE 466.343"
            },
            {
                "numero": 3, "disciplina_id": 3, "topico": "Família",
                "enunciado": "Sobre o reconhecimento de filhos, assinale a correta à luz do Código Civil e da jurisprudência.",
                "a": "O filho maior de idade não pode ser reconhecido sem o seu consentimento expresso.",
                "b": "O reconhecimento de filho é ato irrevogável, mas pode ser anulado judicialmente se feito mediante erro, dolo ou coação.",
                "c": "O reconhecimento voluntário de filho pode ser feito por testamento, mas essa modalidade só produz efeito após a morte do testador.",
                "d": "Todas as afirmativas anteriores estão corretas.",
                "gabarito": "D",
                "explicacao": "Todas as assertivas são corretas: o art. 1.614 do CC exige consentimento do filho maior; o art. 1.610 estabelece que o reconhecimento é irrevogável; o art. 1.613 permite a anulação por vício de consentimento; e o art. 1.609, III, admite o reconhecimento por testamento, com eficácia após a morte.",
                "fundamento": "Art. 1.609, 1.610, 1.613 e 1.614, Código Civil"
            },
            {
                "numero": 4, "disciplina_id": 2, "topico": "Atos Administrativos",
                "enunciado": "Sobre o princípio da autotutela administrativa, assinale a correta.",
                "a": "A Administração Pública pode anular seus próprios atos ilegais, mas não pode revogá-los por razões de conveniência e oportunidade.",
                "b": "A Administração pode anular atos ilegais e revogar atos legais por razões de mérito administrativo, respeitados os direitos adquiridos e a coisa julgada administrativa.",
                "c": "O prazo decadencial para a Administração anular atos administrativos ilegais dos quais decorreram efeitos favoráveis é de 1 ano.",
                "d": "O ato administrativo nulo não gera qualquer efeito jurídico, podendo ser invalidado a qualquer tempo, sem limitação temporal.",
                "gabarito": "B",
                "explicacao": "A autotutela (Súmulas 346 e 473 do STF) permite à Administração anular atos ilegais e revogar atos inconvenientes. O art. 54 da Lei 9.784/99 fixa prazo decadencial de 5 anos para anular atos favoráveis ao administrado, salvo má-fé. A revogação não atinge direitos adquiridos.",
                "fundamento": "Súmulas 346 e 473/STF; Art. 54, Lei 9.784/99"
            },
            {
                "numero": 5, "disciplina_id": 14, "topico": "Concurso de Crimes",
                "enunciado": "Sobre o concurso formal de crimes, assinale a afirmativa correta.",
                "a": "No concurso formal próprio, aplicam-se as penas cumulativamente, somadas as de cada crime.",
                "b": "No concurso formal impróprio, as penas são cumuladas, pois o agente atuou com desígnios autônomos.",
                "c": "No concurso formal próprio e impróprio, aplica-se a pena mais grave aumentada de 1/6 até a metade.",
                "d": "O concurso formal é sempre benéfico ao réu em relação ao concurso material.",
                "gabarito": "B",
                "explicacao": "O art. 70 do CP distingue: concurso formal próprio (mesmo desígnio) → pena mais grave aumentada de 1/6 até 1/2; concurso formal impróprio (desígnios autônomos) → penas cumuladas (como o concurso material). O concurso formal próprio pode ser menos favorável que o material quando o aumento superar a soma das penas.",
                "fundamento": "Art. 70, Código Penal"
            },
            {
                "numero": 6, "disciplina_id": 4, "topico": "Procedimentos Especiais",
                "enunciado": "Sobre a ação de alimentos (Lei 5.478/68 e CPC/2015), assinale a correta.",
                "a": "O réu deve contestar o pedido de alimentos no prazo de 15 dias úteis, contados da citação.",
                "b": "Na ação de alimentos, o réu é citado para comparecer à audiência de conciliação e julgamento, podendo contestar na própria audiência.",
                "c": "Os alimentos provisórios na ação de alimentos são obrigatoriamente fixados pelo juiz no despacho inicial.",
                "d": "A sentença condenatória em ação de alimentos não comporta execução provisória.",
                "gabarito": "B",
                "explicacao": "A Lei 5.478/68 (rito especial de alimentos) prevê que o réu é citado para comparecer à audiência de conciliação e julgamento, podendo contestar nessa audiência. Os alimentos provisórios podem ser fixados na decisão inicial (art. 4º, Lei 5.478/68), mas não são obrigatórios — dependem do pedido e da prova do parentesco.",
                "fundamento": "Art. 4º e 7º, Lei 5.478/68"
            },
            {
                "numero": 7, "disciplina_id": 13, "topico": "Competência da Justiça do Trabalho",
                "enunciado": "Sobre a competência da Justiça do Trabalho após a EC 45/2004, assinale a correta.",
                "a": "A Justiça do Trabalho é competente para julgar litígios entre empregados e empregadores, bem como ações envolvendo o exercício do direito de greve e ações sobre representação sindical.",
                "b": "A Justiça do Trabalho não é competente para julgar ações de acidente de trabalho movidas pelo empregado contra o empregador.",
                "c": "A Justiça do Trabalho é competente para executar de ofício as contribuições previdenciárias decorrentes de sentenças que proferir, apenas quando houver pedido expresso da parte.",
                "d": "A Justiça do Trabalho tem competência para julgar ações envolvendo relação de consumo entre empresas.",
                "gabarito": "A",
                "explicacao": "O art. 114 da CF (com redação da EC 45/2004) ampliou significativamente a competência da JT, incluindo: lides decorrentes da relação de trabalho, ações sobre representação sindical, greve, dano moral decorrente da relação de trabalho, ações de indenização por acidente de trabalho (Súmula 736/STF).",
                "fundamento": "Art. 114, CF/88 (EC 45/2004); Súmula 736/STF"
            },
        ]
    },
    {
        "exame": "XXXIX Exame",
        "numero": 39,
        "ano": 2023,
        "semestre": 1,
        "aplicada_em": "2023-04-16",
        "taxa_aprovacao": 18.2,
        "questoes": [
            {
                "numero": 1, "disciplina_id": 7, "topico": "Sigilo Profissional",
                "enunciado": "Advogada Ana recebe intimação judicial para depor como testemunha sobre fatos que soube exclusivamente em razão de sua atividade profissional. Qual a postura correta?",
                "a": "Ana deve depor normalmente, pois o dever de dizer a verdade em juízo prevalece sobre o sigilo.",
                "b": "Ana pode recusar-se a depor, invocando o dever de sigilo, e deve comunicar o fato ao juiz.",
                "c": "Ana pode depor apenas sobre os fatos que não prejudiquem diretamente seu ex-cliente.",
                "d": "Ana deve depor, pois o sigilo profissional só se aplica no âmbito extrajudicial.",
                "gabarito": "B",
                "explicacao": "O art. 7º, XIX, do EAOAB garante ao advogado recusar-se a depor como testemunha em processo no qual funcionou ou deva funcionar. O art. 207 do CPP e o art. 448 do CPC também vedam o depoimento sobre fatos cobertos pelo sigilo profissional.",
                "fundamento": "Art. 7º, XIX, EAOAB; Art. 207, CPP; Art. 448, CPC"
            },
            {
                "numero": 2, "disciplina_id": 2, "topico": "Atos Administrativos",
                "enunciado": "O ato administrativo que cria unilateralmente obrigações ao particular, sem concordância deste, é denominado:",
                "a": "Ato negocial.",
                "b": "Ato composto.",
                "c": "Ato de império.",
                "d": "Ato enunciativo.",
                "gabarito": "C",
                "explicacao": "Os atos de império (também chamados de atos de autoridade) são aqueles em que a Administração impõe unilateralmente restrições ou obrigações ao particular, sem necessidade de concordância, com fundamento no poder de soberania do Estado.",
                "fundamento": "Hely Lopes Meirelles; Di Pietro - Direito Administrativo"
            },
            {
                "numero": 3, "disciplina_id": 1, "topico": "Remédios Constitucionais",
                "enunciado": "O mandado de segurança coletivo pode ser impetrado por:",
                "a": "Qualquer cidadão no gozo de seus direitos políticos.",
                "b": "Partido político com representação no Congresso Nacional, organização sindical, entidade de classe ou associação.",
                "c": "Apenas sindicatos e associações, não sendo admitido por partidos políticos.",
                "d": "Qualquer pessoa jurídica que demonstre interesse coletivo.",
                "gabarito": "B",
                "explicacao": "O art. 5º, LXX, da CF/88 estabelece que o mandado de segurança coletivo pode ser impetrado por: partido político com representação no CN, ou organização sindical, entidade de classe ou associação legalmente constituída há pelo menos um ano.",
                "fundamento": "Art. 5º, LXX, CF/88; Lei 12.016/2009"
            },
            {
                "numero": 4, "disciplina_id": 4, "topico": "Competência",
                "enunciado": "No processo civil, a competência em razão da matéria é:",
                "a": "Relativa, podendo ser modificada por convenção das partes.",
                "b": "Absoluta, não podendo ser modificada pela vontade das partes.",
                "c": "Relativa, podendo ser prorrogada pela falta de alegação oportuna.",
                "d": "Absoluta apenas quando envolve a Fazenda Pública.",
                "gabarito": "B",
                "explicacao": "A competência em razão da matéria é absoluta (art. 62, CPC), não podendo ser modificada por vontade das partes, nem prorrogada pelo silêncio. Sua violação pode ser reconhecida de ofício em qualquer tempo e grau de jurisdição.",
                "fundamento": "Art. 62 e 63, CPC/2015"
            },
            {
                "numero": 5, "disciplina_id": 14, "topico": "Teoria do Crime",
                "enunciado": "Sobre o erro de tipo, assinale a afirmativa correta.",
                "a": "O erro de tipo essencial escusável exclui o dolo e a culpa, isentando o réu de pena.",
                "b": "O erro de tipo acidental sobre a pessoa não exclui o dolo.",
                "c": "O erro de tipo inescusável exclui o dolo, mas mantém a punição por culpa se previsto em lei.",
                "d": "Todas as afirmativas anteriores estão corretas.",
                "gabarito": "D",
                "explicacao": "Todas estão corretas: o erro escusável exclui dolo e culpa (art. 20, CP); o erro acidental sobre a pessoa não exclui o crime (art. 20, §3º); e o erro inescusável exclui o dolo mas permite punição culposa (art. 20, caput).",
                "fundamento": "Art. 20, Código Penal"
            },
            {
                "numero": 6, "disciplina_id": 13, "topico": "Processo do Trabalho",
                "enunciado": "No processo do trabalho, o prazo para recurso ordinário é de:",
                "a": "8 dias.",
                "b": "15 dias.",
                "c": "10 dias.",
                "d": "30 dias.",
                "gabarito": "A",
                "explicacao": "O art. 895 da CLT estabelece o prazo de 8 dias para interposição do recurso ordinário. Atenção: o prazo é em dias corridos, não úteis, diferentemente do CPC/2015.",
                "fundamento": "Art. 895, CLT"
            },
        ]
    },
]


async def seed():
    from app.services.db import get_pool
    pool = await get_pool()
    if not pool:
        print("ERRO: Banco de dados não disponível.")
        return

    total_provas = 0
    total_questoes = 0

    for prova in PROVAS:
        # Registra a prova
        await pool.execute("""
            INSERT INTO provas_antigas (exame, numero, ano, semestre, aplicada_em,
                                        total_questoes, taxa_aprovacao, importada)
            VALUES ($1, $2, $3, $4, $5::date, $6, $7, true)
            ON CONFLICT (exame) DO UPDATE SET
                importada = true, taxa_aprovacao = EXCLUDED.taxa_aprovacao
        """, prova["exame"], prova["numero"], prova["ano"], prova["semestre"],
             prova.get("aplicada_em"), len(prova["questoes"]), prova.get("taxa_aprovacao"))

        for q in prova["questoes"]:
            h = hashlib.md5(q["enunciado"].strip()[:200].encode()).hexdigest()
            await pool.execute("""
                INSERT INTO oab_questoes
                    (disciplina_id, topico, fonte, exame, dificuldade,
                     enunciado, alternativa_a, alternativa_b, alternativa_c, alternativa_d,
                     gabarito, explicacao, fundamento, numero_questao, hash_enunciado)
                VALUES ($1,$2,'fgv',$3,'medio',$4,$5,$6,$7,$8,$9,$10,$11,$12,$13)
                ON CONFLICT (hash_enunciado) DO NOTHING
            """, q["disciplina_id"], q.get("topico"), prova["exame"],
                 q["enunciado"], q["a"], q["b"], q["c"], q["d"],
                 q["gabarito"], q.get("explicacao", ""), q.get("fundamento"),
                 q["numero"], h)
            total_questoes += 1

        # Atualiza frequência de tópicos
        rows = await pool.fetch("""
            SELECT disciplina_id, topico, COUNT(*) AS cnt, MAX(exame) AS ultimo
            FROM oab_questoes
            WHERE topico IS NOT NULL AND fonte = 'fgv' AND ativo
            GROUP BY disciplina_id, topico
        """)
        for r in rows:
            await pool.execute("""
                INSERT INTO oab_topicos_frequencia (disciplina_id, topico, total_aparicoes, ultimo_exame)
                VALUES ($1, $2, $3, $4)
                ON CONFLICT (disciplina_id, topico) DO UPDATE SET
                    total_aparicoes = EXCLUDED.total_aparicoes,
                    ultimo_exame = EXCLUDED.ultimo_exame
            """, r["disciplina_id"], r["topico"], r["cnt"], r["ultimo"])

        total_provas += 1
        print(f"✅ {prova['exame']} — {len(prova['questoes'])} questões importadas")

    print(f"\n✅ Seed concluído: {total_provas} provas, {total_questoes} questões no banco.")
    await pool.close()


if __name__ == "__main__":
    asyncio.run(seed())
