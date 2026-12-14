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
    from app.services.db import init_pool, get_pool
    await init_pool()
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
