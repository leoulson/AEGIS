"""Educational questions pending review, linked to each source card by SHA-256.

BASE uses the existing case and explanation in the card. EXTRA provides a
second case and explanation. In each list the first alternative is correct.
"""

BASE = {
    "cardiologia.parada-cardiorrespiratoria": [
        "98b04c42985adb77f0f0210ec8c956ef45fe6a545d4c4057eaa4673638f59e99",
        [
            ["Retomar imediatamente as compressões", "O DEA identificou um ritmo sem indicação de choque. A pessoa continua inconsciente e sem respiração normal."],
            ["Esperar a próxima análise do DEA em pausa", "Manter a pausa depois da análise interrompe o fluxo sanguíneo produzido pelas compressões."],
            ["Interromper a RCP por provável retorno da circulação", "O aviso do DEA se refere ao ritmo elétrico. Ele não comprova que o coração voltou a gerar fluxo."],
        ],
    ],
    "dermatologia.atopia": [
        "85e911057cb750f8e8b6483b89b99a2cca59829ec9b07d9bff1a07be2399dbdb",
        [
            ["Investigar uma complicação infecciosa com urgência", "Dor recente e febre em uma criança com eczema levantam suspeita de infecção, inclusive eczema herpético."],
            ["Considerar a dor um marcador habitual de ressecamento", "Ressecamento pode provocar fissuras, mas a associação de dor nova com febre requer investigar complicações."],
            ["Concluir que se trata de alergia alimentar", "A febre e as lesões dolorosas não estabelecem relação com ingestão de alimento e exigem avaliação rápida."],
        ],
    ],
    "emergencia.anafilaxia": [
        "1a191fb5adf95f19591be7b5081e98c1f7f94f2d66aaf386cc6324bbc40f93c3",
        [
            ["Reconhecer provável anafilaxia e iniciar atendimento emergencial", "Alteração da voz e respiração ruidosa após contato com alérgeno conhecido sugerem comprometimento laríngeo, mesmo sem lesões de pele."],
            ["Esperar urticária antes de considerar anafilaxia", "A manifestação laríngea aguda após a exposição pode ser suficiente para a suspeita mesmo sem urticária."],
            ["Exigir hipotensão para reconhecer a emergência", "O risco de obstrução da via aérea já exige atendimento imediato, independentemente da pressão arterial."],
        ],
    ],
    "emergencia.insolacao": [
        "d4a860c8d6ef1b42782e351296cff42fada04d82b504fa54c4769cec5044fe7a",
        [
            ["Suspeitar de golpe de calor e acionar emergência com resfriamento imediato", "Alteração mental durante esforço no calor é sinal de gravidade. A transpiração pode persistir no golpe de calor por esforço."],
            ["Classificar como exaustão simples pela presença de suor", "O suor indica atividade das glândulas sudoríparas, mas não garante que a perda de calor seja suficiente."],
            ["Esperar a pele ficar seca para iniciar resfriamento", "A pele seca não é requisito no golpe de calor por esforço. Adiar o resfriamento aumenta o risco de dano."],
        ],
    ],
    "endocrinologia.hipoglicemia": [
        "458b597a72a103a3aaa5f26b4432a1152bb0a102e98de1f9ec1ac03feb7c9865",
        [
            ["Evitar a via oral e acionar ajuda de emergência", "Há risco de aspiração. A incapacidade de tratar o episódio sem auxílio caracteriza hipoglicemia grave."],
            ["Oferecer pequenas quantidades de suco com colher", "Reduzir o volume de cada gole não garante proteção da via aérea quando a deglutição está comprometida."],
            ["Esperar nova medida para determinar se o quadro é grave", "A alteração neurológica com necessidade de ajuda já caracteriza gravidade e exige assistência imediata."],
        ],
    ],
    "gastroenterologia.cirrose": [
        "f501bd9b944b133a2f4523fd014603b5755b487a57842cd8167f1a0e4f587a7c",
        [
            ["Investigar infecção com urgência, inclusive no líquido ascítico", "Peritonite bacteriana espontânea pode precipitar encefalopatia e ocorrer sem dor abdominal."],
            ["Descartar peritonite pela ausência de dor abdominal", "Na cirrose, febre ou alteração da consciência podem ser os principais sinais de infecção do líquido ascítico."],
            ["Atribuir a sonolência apenas à doença hepática crônica", "Mesmo que exista encefalopatia hepática, é preciso procurar o fator desencadeante e outras causas da alteração mental."],
        ],
    ],
    "ginecologia.preeclampsia": [
        "568d484302257ca20f06ea74a89f964a21aaf47d99e39387f666cfbff9f4917a",
        [
            ["Buscar avaliação obstétrica imediata por possível pré-eclâmpsia", "Hipertensão de início recente e sintomas neurológicos podem indicar comprometimento de órgãos mesmo sem proteinúria documentada."],
            ["Aguardar nova coleta de urina para decidir a urgência", "A investigação de proteína na urina não deve adiar a avaliação da cefaleia intensa e da alteração visual."],
            ["Classificar como hipertensão gestacional sem complicações", "Essa conclusão exige investigar os sintomas que podem refletir comprometimento neurológico materno."],
        ],
    ],
    "hematologia.falciforme": [
        "2012b02204c0e28074abb6588f81bcfd558e3052b586b0f4e50ec7344529c4d2",
        [
            ["Avaliar de imediato síndrome torácica aguda e possível infecção", "Novo infiltrado com febre e queda da saturação sugere a síndrome. Uma pneumonia pode ser o gatilho."],
            ["Considerar pneumonia e excluir síndrome torácica aguda", "Essas condições podem ocorrer juntas. Identificar infecção não afasta a complicação falciforme."],
            ["Aguardar dor torácica para investigar a complicação pulmonar", "Febre e hipoxemia com novo infiltrado justificam investigação urgente mesmo sem relato de dor torácica."],
        ],
    ],
    "infectologia.dengue": [
        "00b47a2dad7e00acc7f61e5039cb810c3fec80a458e34f9b53bd2287d4428df2",
        [
            ["Grupo C agora e D se surgirem sinais de choque", "Dor contínua e vômitos persistentes são sinais de alarme. Perfusão ruim pode preceder a hipotensão."],
            ["Grupo B agora e C se a perfusão piorar", "Os sinais de alarme já afastam o grupo B. A combinação de pulso fraco e extremidades frias sugere choque."],
            ["Grupo D desde a queda da febre", "A defervescência pode coincidir com a fase crítica, mas não define gravidade por si só."],
        ],
    ],
    "infectologia.sifilis": [
        "df6efc2901cc2b4431d03127b8d8bb27c35d16717ef01232090da32f4d66b635",
        [
            ["Iniciar tratamento sem demora e investigar o estágio", "Na gestação, um teste reagente sem tratamento prévio documentado exige ação imediata. O título isolado não data a infecção."],
            ["Aguardar outro VDRL para decidir sobre o tratamento", "Uma segunda coleta pode auxiliar o seguimento, mas aguardar a próxima consulta expõe o feto à infecção."],
            ["Classificar como recente pelo título de 1:32", "Títulos altos também ocorrem em infecções de duração ignorada. É necessária a história clínica e sorológica."],
        ],
    ],
    "nefrologia.litiase": [
        "bc879374297a81d29007e9c4be6bbfbb7380383c756f7be18c135fba2411a371",
        [
            ["Solicitar avaliação hospitalar urgente para possível desobstrução", "Febre e calafrios na presença de hidronefrose sugerem infecção em sistema obstruído, com risco de sepse."],
            ["Aguardar eliminação em casa após alívio da dor", "A analgesia diminui o sintoma, mas não comprova que o fluxo urinário foi restabelecido."],
            ["Usar apenas o diâmetro do cálculo para definir urgência", "O tamanho ajuda a estimar a passagem espontânea. Já a suspeita de infecção com obstrução muda a prioridade."],
        ],
    ],
    "neurologia.enxaqueca": [
        "ccf29ffe2737d9b71713082a2d0a685f04c099db555f1859b8037de3b6389bf3",
        [
            ["Investigar uma causa secundária em caráter emergencial", "Atingir intensidade máxima em segundos é uma mudança importante. Hemorragia subaracnóidea é uma das possibilidades."],
            ["Atribuir a dor à enxaqueca pelo histórico de crises", "O histórico explica as crises anteriores, mas não elimina o risco ligado ao novo padrão de início."],
            ["Usar a melhora com analgésico para excluir hemorragia", "A intensidade pode diminuir em diferentes causas de cefaleia. A velocidade de instalação continua sendo um sinal de alarme."],
        ],
    ],
    "oftalmologia.catarata": [
        "ce701abd4998d00458c77428193743cee6a1ceb0294a8aeca76192e995e1c859",
        [
            ["Investigar a perda visual súbita como emergência", "Queda importante da visão em minutos foge da evolução habitual da catarata. Outras causas podem exigir tratamento urgente."],
            ["Atribuir a perda à progressão usual da catarata", "A opacificação do cristalino relacionada à idade costuma produzir redução gradual da visão."],
            ["Definir a urgência apenas pela presença de dor", "Há causas de perda visual súbita e indolor que ameaçam a visão e exigem atendimento imediato."],
        ],
    ],
    "ortopedia.compartimental": [
        "2e15190942d8fc38ea30f083a0e5556c97fbc8c68e4bf54f87e414ee97843a4b",
        [
            ["Solicitar avaliação cirúrgica imediata por possível síndrome compartimental", "A dor progressiva ao alongamento e o compartimento tenso sugerem risco de isquemia muscular mesmo com pulso palpável."],
            ["Aguardar perda do pulso para confirmar a suspeita", "A circulação de pequenos vasos pode estar comprometida enquanto ainda há fluxo nas artérias maiores."],
            ["Atribuir toda a dor à fratura e reavaliar na próxima consulta", "A piora da dor e a tensão local exigem investigação imediata de uma complicação com risco de lesão permanente."],
        ],
    ],
    "pediatria.gastroenterite": [
        "d1614dd8f7e803a35cf374e8a7bb61d584d4a09e4cf16afcf7f38c7ca8165c7f",
        [
            ["Reconhecer possível choque e buscar atendimento de emergência", "Sonolência, extremidades frias e pulsos fracos sugerem perfusão inadequada após perdas de líquido."],
            ["Manter apenas hidratação oral em casa", "A má perfusão e a alteração da consciência tornam inadequada a observação domiciliar."],
            ["Esperar hipotensão para reconhecer comprometimento circulatório", "A pressão arterial pode permanecer preservada no início do choque em crianças."],
        ],
    ],
    "pediatria.itu": [
        "056780ddac2afd083e295ccd05d787b6a5dd037d24598a1fe314bbe695e047ae",
        [
            ["Encaminhar imediatamente para avaliação pediátrica", "A febre aos dois meses com suspeita de infecção urinária exige avaliação rápida pelo risco de infecção sistêmica."],
            ["Aguardar a cultura em casa antes de procurar atendimento", "A cultura orienta o diagnóstico, mas seu tempo de processamento não deve atrasar o exame do lactente."],
            ["Esperar sintomas urinários específicos para encaminhar", "Nessa idade, a febre pode ser a principal manifestação e a criança não consegue relatar disúria."],
        ],
    ],
    "pneumologia.pneumonia": [
        "adc0aece2f6bf80ce822c771cc6ba61b6721cfbb4e54424fc82338d48a7a12cc",
        [
            ["Encaminhar à emergência por sinais de instabilidade", "Hipotensão, alteração mental e respiração acelerada sugerem doença grave, mesmo com pouca febre."],
            ["Definir o local de cuidado pelo pico de temperatura", "Em idosos a resposta febril pode ser discreta mesmo diante de infecção grave."],
            ["Observar em casa até surgir uma segunda opacidade", "A gravidade clínica já exige atendimento. O número de opacidades não substitui a avaliação da circulação."],
        ],
    ],
    "pneumologia.pneumotorax": [
        "e87064475c4c404af1cd23cc9dcb75123808d8acfc5cf30f15f12d492874ca97",
        [
            ["Reconhecer suspeita de pneumotórax hipertensivo e agir de imediato", "A dispneia com hipotensão e assimetria do exame pulmonar sugere comprometimento da circulação por pressão intratorácica."],
            ["Esperar desvio traqueal para reconhecer a emergência", "Esse sinal pode ser tardio ou estar ausente, inclusive com instabilidade circulatória."],
            ["Exigir radiografia antes da intervenção de emergência", "Com comprometimento respiratório grave e hipotensão, aguardar confirmação por imagem pode atrasar o atendimento."],
        ],
    ],
    "psiquiatria.psicose": [
        "2797e41b9b445ee279b56f6fff112aec7bb424ff18add744ebe89fff5c4410ba",
        [
            ["Avaliar contexto, evolução, sintomas associados e segurança", "Uma experiência perceptiva isolada pode ter diferentes explicações. Curso temporal e repercussão funcional ajudam no diagnóstico."],
            ["Confirmar esquizofrenia pelo caráter auditivo da experiência", "O fenômeno auditivo também pode ocorrer em outros transtornos, condições clínicas e situações sem doença psicótica."],
            ["Descartar risco atual por ter ocorrido uma única vez", "A urgência depende do conteúdo da experiência e das condições de segurança, além de sua frequência."],
        ],
    ],
    "reumatologia.les": [
        "b7cd83127cca514fc216079c1ee963b0074b248181fb3d890005452e5f1b6d5e",
        [
            ["Confirmar e quantificar a proteinúria e avaliar os rins", "O acometimento renal no lúpus pode se manifestar primeiro por alterações na urina, sem sintomas perceptíveis."],
            ["Esperar edema ou dor lombar antes de avaliar", "A ausência de sinais externos não afasta inflamação renal nem perda significativa de proteína."],
            ["Determinar a classe de nefrite com a primeira fita urinária", "A fita detecta proteína de modo semiquantitativo. Ela não identifica o padrão histológico de lesão."],
        ],
    ],
}

EXTRA = {
    "alergia.alimentar": [
        "f535c253b7cd2a0f2c3a3a2c15619cd3e9e38c4728f82e8ddf6916aaf54f866e",
        "A história de reação alimentar e os testes de sensibilização de uma pessoa permanecem inconclusivos. Se a avaliação de risco permitir, qual exame de referência pode esclarecer a relação clínica?",
        "A provocação oral é feita sob supervisão especializada, em ambiente preparado para tratar reações. Uma suspeita de alergia não deve ser testada por conta própria.",
        [
            ["Provocação oral supervisionada", "Permite observar se a exposição controlada desencadeia manifestações clínicas."],
            ["Dosagem isolada de IgE total", "A concentração de IgE total não demonstra reação clínica a um alimento específico."],
            ["Painel amplo de IgE para alimentos sem relação com a história", "Resultados positivos podem refletir sensibilização sem sintomas e aumentar a incerteza diagnóstica."],
        ],
    ],
    "alergia.angioedema": [
        "2fde68da44c2bd7579b859538231017de0a660fc7dc8e07923ee436c2200d387",
        "Em uma forma hereditária de angioedema por deficiência do inibidor de C1, que mediador aumenta a permeabilidade vascular e provoca o edema?",
        "A atividade insuficiente do inibidor de C1 favorece a formação excessiva de bradicinina na via de contato.",
        [
            ["Bradicinina", "O aumento de permeabilidade induzido pela bradicinina favorece a passagem de líquido aos tecidos."],
            ["Histamina", "A histamina participa de formas mastocitárias de angioedema, com mecanismo distinto da deficiência de inibidor de C1."],
            ["IgE específica", "Esse anticorpo pode participar de reações alérgicas imediatas, mas não é o mediador final da via descrita."],
        ],
    ],
    "cardiologia.fibrilacao-atrial": [
        "ff06eefafc2d10f24f929c4910dd302e2c4e5cc66dadd2d505a6b7f2e0eb78e2",
        "Um paciente com fibrilação atrial está em investigação de AVC embólico. Que local cardíaco favorece a formação de trombos por estase nessa arritmia?",
        "A perda de contração atrial coordenada dificulta o esvaziamento do apêndice atrial esquerdo e favorece embolização sistêmica.",
        [
            ["Apêndice atrial esquerdo", "O esvaziamento prejudicado nessa cavidade favorece a estase de sangue."],
            ["Apêndice atrial direito", "Em condições anatômicas habituais, êmbolos originados à direita alcançam primeiro a circulação pulmonar."],
            ["Via de saída do ventrículo esquerdo", "A estase característica da fibrilação ocorre sobretudo no átrio, não na via de ejeção ventricular."],
        ],
    ],
    "cardiologia.hipertensao": [
        "87ff6793d1ef203d867cf3a9701d4ad936d592e2a718167c2643ed621560c2d1",
        "Uma pessoa de 78 anos tem hipertensão sistólica isolada confirmada. Qual alteração vascular associada à idade favorece esse padrão?",
        "Com menor distensibilidade, a aorta acomoda menos volume durante a ejeção ventricular, favorecendo elevação da pressão sistólica.",
        [
            ["Aumento da rigidez aórtica", "A menor capacidade de amortecer a ejeção aumenta a pressão de pulso."],
            ["Maior complacência da aorta", "Uma aorta mais complacente recebe volume com menor elevação de pressão."],
            ["Menor volume de ejeção como único fator", "Mantida a complacência, menor volume ejetado tende a reduzir a variação de pressão."],
        ],
    ],
    "cirurgia.apendicite": [
        "7ddb5d33408d64a4d1e0272de256e78e66c880c29cdaa1c4ae1e5823b8c62c67",
        "Por que a dor de uma apendicite pode se tornar mais bem localizada e piorar ao tossir, depois de um início abdominal difuso?",
        "A irritação do peritônio parietal ativa aferências somáticas, permitindo localização mais precisa. O movimento pode intensificar a dor.",
        [
            ["Extensão da inflamação ao peritônio parietal", "A inervação somática explica o caráter localizado e a piora com o movimento."],
            ["Predomínio crescente da aferência visceral isolada", "A dor visceral inicial tende a ser difusa e de localização pouco precisa."],
            ["Deslocamento do apêndice do umbigo para a pelve", "A mudança na percepção da dor não exige migração anatômica do órgão."],
        ],
    ],
    "cirurgia.colecistite": [
        "dc3411cdea77f638f2e9109369db65835ff99468e9e936d86e166e691962ef20",
        "Na colecistite aguda calculosa, a obstrução de qual ducto impede diretamente o esvaziamento da vesícula biliar?",
        "O ducto cístico comunica a vesícula com a via biliar principal. A obstrução persistente favorece distensão e inflamação da parede vesicular.",
        [
            ["Ducto cístico", "A impactação de um cálculo nesse trajeto compromete a saída de bile da vesícula."],
            ["Ducto pancreático principal", "Esse ducto conduz secreção pancreática e não é a via de saída da vesícula."],
            ["Ducto hepático direito", "Drena parte do fígado e não constitui a conexão direta da vesícula com a via biliar."],
        ],
    ],
    "dermatologia.escabiose": [
        "8c9e76edb4fe77cefb21b847fb2aafdae6b0b1b96b21e58d54e2330e47fbbf05",
        "Um adulto tem prurido noturno e pequenas linhas sinuosas entre os dedos. Qual processo forma os sulcos típicos da escabiose?",
        "A fêmea do ácaro escava túneis no estrato córneo. O prurido decorre em parte da resposta imunológica do hospedeiro.",
        [
            ["Escavação do estrato córneo pelo ácaro", "Os túneis superficiais correspondem aos sulcos visíveis no exame de pele."],
            ["Dilatação transitória dos vasos da derme", "Alteração vascular pode produzir vermelhidão, mas não forma túneis na epiderme."],
            ["Obstrução dos folículos por sebo", "O bloqueio folicular favorece comedões e não explica o trajeto sinuoso interdigital."],
        ],
    ],
    "dermatologia.psoriase": [
        "afea90e67fcc6ee9310aa5b4e287710aa679d2407c1daaef74de985894547582",
        "Uma pessoa com psoríase apresenta placas lisas, avermelhadas e bem delimitadas em ambas as axilas, com pouca escama. Que variante pode ter esse aspecto?",
        "A psoríase inversa acomete dobras cutâneas. A umidade e o atrito local tornam a descamação menos evidente.",
        [
            ["Psoríase inversa", "A distribuição em dobras e as superfícies lisas são compatíveis com essa apresentação."],
            ["Psoríase gutata", "Costuma produzir múltiplas lesões pequenas em gotas, especialmente no tronco e nos membros."],
            ["Psoríase eritrodérmica", "Caracteriza-se por acometimento cutâneo extenso, em vez de placas restritas às axilas."],
        ],
    ],
    "emergencia.monoxido-carbono": [
        "0fc08ec1d489de5e76fbdaa5211e3caf5ec808cfaeb717c218f65eb48845bce3",
        "Uma pessoa deixou um local com suspeita de exposição a monóxido de carbono há várias horas e já recebeu oxigênio. A carboxiemoglobina está baixa. Qual é a limitação dessa dosagem?",
        "A carboxiemoglobina diminui após o fim da exposição e o oxigênio acelera sua eliminação. O tempo de coleta interfere na interpretação.",
        [
            ["O resultado pode subestimar a exposição inicial", "A concentração medida agora pode ser menor que a existente durante os sintomas."],
            ["O resultado exclui intoxicação anterior", "Um valor tardio baixo não descarta exposição clinicamente relevante horas antes."],
            ["A concentração representa o pico de exposição", "O exame fornece a concentração no momento da coleta. A reconstrução do evento também depende da história."],
        ],
    ],
    "emergencia.sincope": [
        "6f971ef4730cf3495641374aeeebb4a0c87185e24a9811817af2c8a3c8ee285c",
        "Apesar de terem desencadeantes diferentes, qual mecanismo comum explica a perda transitória de consciência nas síncopes reflexa, ortostática e cardíaca?",
        "A síncope resulta de redução transitória da perfusão cerebral global. O débito cardíaco e a resistência vascular podem contribuir em proporções distintas.",
        [
            ["Hipoperfusão cerebral global transitória", "A queda breve de fluxo cerebral compromete a consciência, que retorna quando a perfusão melhora."],
            ["Descarga elétrica cortical excessiva", "Esse mecanismo caracteriza uma crise epiléptica, um dos diagnósticos diferenciais."],
            ["Isquemia restrita à retina de um olho", "Ela pode comprometer a visão monocular, mas não explica o mecanismo comum de perda da consciência."],
        ],
    ],
    "endocrinologia.diabetes-tipo-2": [
        "aa03bea566d3774acebdfd395b82defac9ecf0d298c898e2ba747a12bf44c35d",
        "Na fase inicial de resistência à insulina, a glicemia pode permanecer normal. Que resposta das células beta ajuda a manter esse equilíbrio?",
        "Enquanto houver reserva funcional, as células beta podem aumentar a secreção de insulina. A hiperglicemia surge se a compensação se torna insuficiente.",
        [
            ["Aumento compensatório da secreção de insulina", "Mais insulina pode contrabalançar temporariamente a menor resposta dos tecidos."],
            ["Aumento da secreção de glucagon pelas células beta", "O glucagon é secretado pelas células alfa e favorece a produção hepática de glicose."],
            ["Redução da secreção de insulina", "Uma queda de secreção diante de maior resistência tende a elevar a glicemia."],
        ],
    ],
    "endocrinologia.hipotireoidismo": [
        "b76415596a353a197041b0ba5e81e12bbb3cf9d934e928ab66d445208b569cad",
        "Em um adulto fora de doença aguda, o TSH permanece elevado em duas avaliações e o T4 livre continua normal. Qual padrão laboratorial está presente?",
        "No hipotireoidismo primário subclínico, o aumento do estímulo hipofisário ainda mantém o T4 livre no intervalo de referência.",
        [
            ["Hipotireoidismo subclínico", "A elevação persistente do TSH com T4 livre preservado caracteriza o padrão."],
            ["Hipotireoidismo primário manifesto", "Na forma manifesta espera-se T4 livre abaixo da referência."],
            ["Hipertireoidismo subclínico", "Nessa condição, o TSH está reduzido e os hormônios tireoidianos permanecem no intervalo normal."],
        ],
    ],
    "gastroenterologia.celiaca": [
        "48c32c02444cc8c61d5fc9bcca519c7e2e136de8f42a1113e3f1ae7ea7e86266",
        "Uma pessoa com doença celíaca ativa apresenta deficiência de ferro. Que alteração na biópsia do intestino delgado ajuda a explicar a má absorção?",
        "A resposta imunológica ao glúten pode lesar vilosidades e diminuir a área de contato da mucosa com os nutrientes.",
        [
            ["Atrofia das vilosidades intestinais", "A redução da superfície absortiva prejudica a captação de nutrientes."],
            ["Aumento isolado da altura das vilosidades", "Vilosidades mais altas não representam a perda de superfície típica dessa enteropatia."],
            ["Metaplasia intestinal do esôfago", "É uma alteração de outro órgão e não reduz a superfície absortiva do duodeno."],
        ],
    ],
    "gastroenterologia.pancreatite": [
        "88faafc3fd2af23eea05e21fadffd0197b7dafc9145dc08c6a4fcdfa85ecea47",
        "Dois pacientes têm pancreatite aguda confirmada. O primeiro apresenta lipase muito maior que o segundo. É possível ordenar a gravidade apenas com esse dado?",
        "A magnitude da elevação da lipase não reflete de modo confiável o risco de falência orgânica. É preciso avaliar a evolução e as complicações.",
        [
            ["Não, a avaliação deve incluir disfunção orgânica", "A repercussão sistêmica e a persistência de falência orgânica orientam a avaliação de gravidade."],
            ["Sim, a maior lipase demonstra necrose mais extensa", "O valor sérico da enzima não mede a extensão da necrose."],
            ["Sim, a menor lipase exclui complicações sistêmicas", "Mesmo elevações menores podem acompanhar quadros com comprometimento de outros órgãos."],
        ],
    ],
    "geriatria.delirium": [
        "75e4e0506f7e53dd108d8a62383c93c7ec1ade4408ba888e249d0d87316704ea",
        "Em uma enfermaria clínica comum, uma pessoa idosa tornou-se subitamente retraída e desatenta. Qual ferramenta breve pode apoiar a avaliação de delirium por um profissional capacitado?",
        "O 4AT investiga alerta, orientação, atenção e mudança aguda ou flutuante. A avaliação clínica deve prosseguir para confirmar o quadro e investigar a causa.",
        [
            ["4AT", "Inclui características temporais e alterações de atenção típicas do delirium, inclusive na forma hipoativa."],
            ["Escala de Glasgow isolada", "Ajuda a descrever a responsividade, mas não examina especificamente a flutuação recente da atenção."],
            ["Índice de Barthel isolado", "Mede independência em atividades básicas e não foi desenhado para identificar alteração cognitiva aguda."],
        ],
    ],
    "geriatria.fragilidade": [
        "35fa7ee4bb585a352addba9ba94b1557141103fc3bc243c316cfd4ac660dc20b",
        "Uma idosa atende aos critérios de Fried para perda de peso involuntária e exaustão. A força, a marcha e o nível de atividade estão preservados. Como classificar esse fenótipo?",
        "Na definição original de Fried, um ou dois componentes indicam o estágio intermediário de pré-fragilidade. Três ou mais indicam fragilidade.",
        [
            ["Pré-fragilidade", "Há dois dos cinco componentes do fenótipo físico."],
            ["Robustez", "Nesse modelo, robustez corresponde à ausência dos cinco componentes."],
            ["Fragilidade estabelecida", "São necessários pelo menos três critérios nesse modelo. A paciente apresenta dois."],
        ],
    ],
    "geriatria.quedas": [
        "e4ff4d7098230544e5043830d71bd864e89379a790bd52385048538bfb425d62",
        "Uma pessoa idosa relata desequilíbrio, tontura ao levantar e dificuldade para enxergar o caminho até o banheiro à noite. Qual plano aborda os fatores descritos?",
        "A prevenção é individualizada e combina avaliação de causas clínicas, revisão do ambiente e intervenções funcionais adequadas.",
        [
            ["Avaliar pressão postural, visão, iluminação e equilíbrio", "O plano investiga sintomas ao levantar e inclui fatores pessoais e ambientais relacionados à queda."],
            ["Trocar apenas a lâmpada do corredor", "Melhorar a iluminação pode ajudar, mas a tontura postural e o desequilíbrio permanecem sem avaliação."],
            ["Orientar repouso prolongado para evitar deslocamentos", "A perda de condicionamento pode piorar força e equilíbrio, sem esclarecer a causa da tontura."],
        ],
    ],
    "geriatria.sarcopenia": [
        "811a69ba9a61336f5a4e0ae16f45bfc04a327e9e5ec6b22c48e8aa3bfa2811f2",
        "Uma pessoa idosa apresenta baixa força de preensão, baixa quantidade muscular confirmada e marcha lenta em testes válidos. Como o EWGSOP2 classifica o quadro?",
        "Na classificação europeia, força baixa sugere sarcopenia, quantidade ou qualidade muscular reduzida a confirma e desempenho físico ruim indica gravidade.",
        [
            ["Sarcopenia grave", "Os três componentes estão presentes, incluindo baixo desempenho físico."],
            ["Sarcopenia apenas provável", "A baixa quantidade muscular documentada já permite avançar além da suspeita baseada na força."],
            ["Sarcopenia confirmada sem critério de gravidade", "A marcha lenta em teste válido representa redução de desempenho físico e preenche o componente de gravidade."],
        ],
    ],
    "ginecologia.ectopica": [
        "c2063f601953c87acdd1045c73098485a1f50542e254c2374ace49bfd73a1498",
        "Uma pessoa com suspeita de gestação ectópica apresenta dor abdominal súbita, palidez e desmaio. Qual complicação precisa ser considerada imediatamente?",
        "Uma gestação tubária pode romper e provocar hemorragia intraperitoneal. A combinação descrita exige avaliação emergencial mesmo quando há pouco sangramento vaginal.",
        [
            ["Ruptura com hemorragia interna", "A perda de sangue para o abdome pode causar hipoperfusão e síncope."],
            ["Desconforto habitual do crescimento uterino", "Dor súbita acompanhada de desmaio e palidez não deve ser atribuída a uma alteração fisiológica."],
            ["Sangramento limitado à cavidade vaginal", "O volume exteriorizado não reflete necessariamente o volume perdido dentro do abdome."],
        ],
    ],
    "ginecologia.endometriose": [
        "5fd551f2cf835497edf6356c1d840e9d5ad7430446fab8e2f2ba05062056460d",
        "Duas pacientes com endometriose têm sintomas e imagens semelhantes. Uma deseja engravidar agora e a outra não. Qual fator muda a discussão terapêutica?",
        "A escolha considera a dor, a repercussão funcional e os planos reprodutivos. A supressão hormonal usada para controlar sintomas pode ser incompatível com a tentativa imediata de concepção.",
        [
            ["O momento em que cada uma pretende engravidar", "O benefício de controlar a dor deve ser discutido à luz dos objetivos reprodutivos individuais."],
            ["Apenas o tamanho da maior lesão", "A imagem não resume o impacto da doença nem as preferências da paciente."],
            ["A necessidade de cirurgia em toda paciente que deseja engravidar", "A decisão cirúrgica depende da situação clínica e dos benefícios e riscos previstos para cada caso."],
        ],
    ],
    "hematologia.b12": [
        "0bd08e7a574877487b13c0b209a6d83e4624f36fd10a02cb13d0b60b0a3e7ae0",
        "Anos após gastrectomia total, uma pessoa com alimentação variada desenvolve deficiência de vitamina B12. Qual etapa ficou comprometida mesmo com o íleo preservado?",
        "As células parietais gástricas secretam fator intrínseco. Ele se liga à cobalamina e participa da absorção no íleo terminal.",
        [
            ["Produção de fator intrínseco", "A gastrectomia elimina a fonte gástrica dessa proteína necessária à via normal de absorção."],
            ["Produção do fator intrínseco pelo íleo", "É no íleo que ocorre a absorção do complexo, mas o fator intrínseco é produzido no estômago."],
            ["Síntese de B12 pelas células parietais", "As células parietais produzem o fator intrínseco. A vitamina é obtida pela alimentação ou suplementação."],
        ],
    ],
    "hematologia.ferropriva": [
        "2352907c18e7568263224ef1c8fcdd2503b370e662ffb98176aedfe248f62dc6",
        "Um adulto com anemia microcítica e inflamação sistêmica tem ferritina dentro da referência. Qual a limitação desse resultado?",
        "A ferritina pode aumentar com a resposta inflamatória e mascarar estoques reduzidos. A saturação de transferrina e outros achados ajudam na interpretação.",
        [
            ["A inflamação pode ocultar deficiência de ferro", "A ferritina comporta-se como proteína de fase aguda e pode subir apesar da falta de ferro."],
            ["A ferritina normal confirma reserva adequada em qualquer contexto", "A relação entre a ferritina e os estoques se altera durante a inflamação."],
            ["A microcitose já comprova deficiência absoluta", "Hemácias pequenas também ocorrem em outras condições, como talassemias."],
        ],
    ],
    "infectologia.hanseniase": [
        "13da31c84f8e7af45c817b6ef04c5d3da79506173c4265e1bff5935682aca608",
        "Uma placa de hanseníase apresenta redução de sensibilidade e de suor. Qual estrutura ajuda a explicar os dois achados?",
        "O comprometimento dos nervos periféricos pode afetar fibras de sensibilidade e fibras autonômicas da pele.",
        [
            ["Nervos periféricos da região", "A lesão neural prejudica tanto a percepção de estímulos quanto o controle da sudorese."],
            ["Camada córnea da epiderme", "Alterações de queratinização podem causar descamação, porém não explicam a perda sensitiva localizada."],
            ["Glândulas sebáceas isoladamente", "As glândulas sebáceas produzem sebo e não conduzem os estímulos de dor e temperatura."],
        ],
    ],
    "infectologia.tuberculose": [
        "834e71bbd469d09514331a901733c8efed4f19841103946900c332286aae8ca4",
        "Um adulto investigado após contato domiciliar apresenta IGRA positivo. A equipe excluiu tuberculose ativa. O que o exame positivo indica neste contexto?",
        "O IGRA identifica resposta imune celular a antígenos. O diagnóstico de infecção latente depende também da exclusão de doença ativa.",
        [
            ["Infecção latente por tuberculose", "A resposta imune é compatível com infecção e a investigação afastou doença ativa."],
            ["Doença pulmonar transmissível", "O exame não demonstra eliminação de bacilos pelas vias respiratórias."],
            ["Imunidade definitiva contra adoecimento futuro", "O risco de progressão persiste e depende, entre outros fatores, da imunidade celular."],
        ],
    ],
    "intensiva.desmame": [
        "52e1d56c677f1941c3bdf8e5cb9238ffbecbf6346858fe21e0553f938d38e09e",
        "Durante teste de respiração espontânea, um paciente desenvolve esforço respiratório progressivo e instabilidade hemodinâmica. Que raciocínio deve orientar a equipe?",
        "A intolerância exige recuperar suporte adequado e investigar fatores reversíveis, inclusive desequilíbrio entre demanda e capacidade respiratória, antes de novo teste.",
        [
            ["Reavaliar a causa da intolerância e restabelecer suporte adequado", "A piora clínica indica que a demanda atual pode exceder a reserva cardiorrespiratória."],
            ["Usar apenas a saturação para decidir se o teste foi tolerado", "O esforço respiratório e a estabilidade circulatória também fazem parte da avaliação."],
            ["Concluir que a dependência do ventilador será permanente", "Falhar em uma tentativa não estabelece irreversibilidade. A condição pode mudar com o tratamento da causa."],
        ],
    ],
    "intensiva.sdra": [
        "688f6ffe5bc961f032bdfecd3a660b4ddb352f8f528dd1254555413ecc15a2dd",
        "Em uma região pulmonar com alvéolos inundados e sem ventilação, o fluxo sanguíneo permanece. Qual mecanismo contribui para a hipoxemia na SDRA?",
        "O sangue atravessa unidades perfundidas sem entrar em contato com gás alveolar ventilado e mistura-se ao sangue oxigenado das demais unidades.",
        [
            ["Shunt intrapulmonar", "Há perfusão sem ventilação, com relação ventilação/perfusão igual a zero naquela região."],
            ["Espaço morto alveolar", "O espaço morto corresponde ao padrão inverso, com ventilação desperdiçada por ausência ou redução da perfusão."],
            ["Redução uniforme da perfusão em todo o pulmão", "O enunciado descreve manutenção regional do fluxo através de alvéolos que não recebem ar."],
        ],
    ],
    "mfc.atividade-fisica": [
        "aaea85f917f98eefca5a9658139d1e6758307ab37b1b1237bae362f3396322c8",
        "Uma pessoa de 42 anos sem restrições clínicas pratica atividade aeróbica vigorosa por 25 minutos em três dias da semana. Como esse total se compara ao limite inferior aeróbico semanal da OMS para adultos?",
        "Três sessões de 25 minutos somam 75 minutos vigorosos. A recomendação geral inclui 75 a 150 minutos semanais de atividade vigorosa ou equivalente.",
        [
            ["Alcança o limite inferior para atividade vigorosa", "O volume semanal corresponde a 75 minutos nessa intensidade."],
            ["Fica 75 minutos abaixo do mínimo para atividade vigorosa", "O limite de 150 minutos como mínimo se refere à atividade moderada, não à vigorosa."],
            ["Excede o limite superior para atividade vigorosa", "O total está no início da faixa recomendada. A questão se refere apenas ao componente aeróbico."],
        ],
    ],
    "mfc.decisao-compartilhada": [
        "86a0eb1b3a769963f31e53a48c56862431e3ceab10f4ae6bbd927d4a1169a9d9",
        "Uma tabela compara o risco de um mesmo evento em duas opções. A primeira informa 2 casos em 100 pessoas ao ano. A segunda informa 6 casos em 100 pessoas em cinco anos. O que falta antes de comparar?",
        "É preciso usar horizontes de tempo comparáveis, populações semelhantes e denominadores consistentes. O risco acumulado não precisa crescer linearmente.",
        [
            ["Apresentar os dois riscos no mesmo período", "As frequências só permitem comparação direta quando o horizonte temporal também é equivalente."],
            ["Concluir que a segunda opção triplica o risco", "Dividir seis por dois ignora a diferença de duração do seguimento."],
            ["Dividir seis por cinco e tratar o resultado como risco anual exato", "O cálculo pressupõe uma distribuição temporal que não foi fornecida."],
        ],
    ],
    "nefrologia.drc": [
        "f82fbebe7b1f5619e5f336a2a39a4827435f2fd059c8ab09cbb8db8719ea3b3b",
        "Um adulto apresenta uma única TFGe de 52 mL/min/1,73 m², sem exames anteriores nem outros sinais de cronicidade. O que falta para classificar a alteração como crônica?",
        "O diagnóstico de doença renal crônica exige evidência de alteração estrutural ou funcional por pelo menos três meses. É preciso avaliar desde já possíveis causas agudas.",
        [
            ["Demonstrar duração de pelo menos três meses", "Dados anteriores, achados de cronicidade ou medidas ao longo do tempo podem demonstrar essa duração."],
            ["Comprovar também albuminúria intensa", "A filtração persistentemente abaixo de 60 pode preencher o critério mesmo sem albuminúria."],
            ["Observar a presença de edema", "Edema pode estar ausente e, quando presente, não estabelece a duração da alteração."],
        ],
    ],
    "nefrologia.lra": [
        "af9d5a5d81088a85f1b6a6d22ca3c41093d2717abd79c736374918443673670f",
        "Um paciente de 70 kg apresenta diurese medida de 25 mL por hora durante sete horas, sem elevação detectável da creatinina. Como interpretar o débito urinário?",
        "A diurese é de aproximadamente 0,36 mL/kg/h. O valor abaixo de 0,5 mL/kg/h por pelo menos seis horas satisfaz o critério urinário de lesão renal aguda.",
        [
            ["Atende ao critério urinário de lesão renal aguda", "O volume por quilo de peso e o período observado preenchem o critério."],
            ["Não atende porque a creatinina está estável", "Os critérios de diurese e de creatinina são independentes."],
            ["Só é possível classificar após 24 horas sem urinar", "A redução parcial da diurese já pode preencher o critério em seis horas."],
        ],
    ],
    "neurologia.epilepsia": [
        "cc083b2945a5baa9c2fe5e28b1995aea35d3a391493262093df34fb7c76a49d4",
        "Uma crise começa com abalos da mão direita, observados antes da perda de consciência e de movimentos tônico-clônicos bilaterais. Como classificar essa evolução?",
        "O início motor unilateral observado sugere uma rede focal com propagação posterior para ambos os hemisférios.",
        [
            ["Crise focal com evolução tônico-clônica bilateral", "A manifestação localizada precede o comprometimento bilateral."],
            ["Crise tônico-clônica de início generalizado", "O envolvimento de ambos os lados no fim da crise não define seu início."],
            ["Crise de início desconhecido", "Neste relato há informação útil sobre a primeira manifestação motora."],
        ],
    ],
    "neurologia.parkinson": [
        "23d1b464a661f301194bcf191fe630b81c3dd80b7792fecddb06490d6dd326ff",
        "Qual via neurotransmissora é especialmente afetada na doença de Parkinson e contribui para a lentidão dos movimentos?",
        "A perda de neurônios dopaminérgicos da substância negra modifica a função dos circuitos motores dos núcleos da base.",
        [
            ["Via dopaminérgica nigroestriatal", "Ela liga a substância negra ao estriado e participa da modulação motora."],
            ["Via dopaminérgica tuberoinfundibular", "Essa via está mais ligada à regulação hipofisária da prolactina."],
            ["Via colinérgica da junção neuromuscular", "Defeitos da transmissão nessa junção produzem fraqueza, por mecanismo diferente da bradicinesia parkinsoniana."],
        ],
    ],
    "oftalmologia.descolamento-retina": [
        "2d1d1747943e718e16365734d844dec6f1bfb1fe987ea78269298e4161004b7e",
        "Em um descolamento de retina regmatogênico, qual alteração permite a entrada de líquido sob a retina?",
        "Uma ruptura de espessura total permite a passagem de líquido vítreo para o espaço sub-retiniano, separando a retina neurossensorial do epitélio pigmentar.",
        [
            ["Rotura ou buraco na retina", "A comunicação criada pela rotura é característica desse mecanismo."],
            ["Tração sem rotura retiniana", "Quando a tração eleva a retina sem uma abertura, o mecanismo é tracional."],
            ["Extravasamento vascular sem rotura", "O acúmulo de líquido por extravasamento sem abertura caracteriza um mecanismo exsudativo."],
        ],
    ],
    "oftalmologia.glaucoma": [
        "fbd6ad67af8e9d8cb7736dbdbcbae0338a13244030b5e4020d96b6c354e7cb02",
        "Um oftalmologista quer acompanhar a repercussão funcional do glaucoma sobre a visão periférica. Qual exame mede diretamente esse aspecto?",
        "A campimetria mede a sensibilidade em diferentes pontos do campo visual. Medidas funcionais complementam a avaliação estrutural.",
        [
            ["Campimetria automatizada", "O exame mapeia áreas de redução da sensibilidade visual."],
            ["Tonometria", "Mede a pressão intraocular, que é um fator de risco modificável."],
            ["Gonioscopia", "Permite examinar o ângulo da câmara anterior e auxilia na classificação do glaucoma."],
        ],
    ],
    "oncologia.colorretal": [
        "801c14e80aa380ca9386763b27742e2b62ec05ee7ef3145a7151142646ffa35a",
        "Em uma colonoscopia com lesão suspeita no cólon, que informação a análise histopatológica da biópsia acrescenta à imagem endoscópica?",
        "A imagem orienta a coleta. O exame do tecido pode demonstrar malignidade e identificar o tipo histológico, enquanto o estadiamento exige informações adicionais.",
        [
            ["Caracterização microscópica do tecido amostrado", "A arquitetura e as características celulares ajudam a definir a natureza da lesão."],
            ["Mapeamento completo das metástases distantes", "Uma amostra da lesão primária não determina a presença de doença em outros órgãos."],
            ["Quantificação de sangue oculto eliminado nas fezes", "O teste fecal pesquisa hemoglobina nas fezes e responde a outra pergunta diagnóstica."],
        ],
    ],
    "oncologia.mama": [
        "f03e718bb12f2c6de5f967247643745c1bce45c6ad409d196efbc7454e80411c",
        "A avaliação de uma massa mamária revelou um achado suspeito na imagem. Qual procedimento permite examinar a arquitetura do tecido e estabelecer a natureza histológica da lesão?",
        "A biópsia de tecido orientada pelo achado permite análise histopatológica. O resultado deve ser correlacionado ao exame clínico e à imagem.",
        [
            ["Biópsia por agulha grossa", "Obtém fragmentos de tecido para estudo da arquitetura e das células."],
            ["Mamografia com incidências adicionais", "Pode esclarecer a imagem, mas não fornece tecido para estudo histológico."],
            ["Ultrassonografia com Doppler", "Avalia características da lesão e do fluxo sanguíneo, sem coletar tecido."],
        ],
    ],
    "ortopedia.quadril": [
        "1e4750df03f0a37b7bd6612d0ccad252c202380e391a50f23ae13ae657881291",
        "Uma pessoa de 79 anos fratura o colo do fêmur ao cair da própria altura, sem colisão ou trauma adicional. Qual característica torna o episódio sugestivo de fragilidade óssea?",
        "A energia envolvida na fratura orienta a investigação de fragilidade. Fratura do quadril após trauma de baixa energia justifica avaliar a saúde óssea e o risco de novas quedas.",
        [
            ["A fratura após trauma de baixa energia", "Uma queda da própria altura é um exemplo típico de mecanismo de baixa energia."],
            ["A idade acima de 75 anos, independentemente do trauma", "A idade aumenta o risco, mas não define sozinha se o mecanismo foi de baixa energia."],
            ["A localização no colo femoral, independentemente da energia", "Traumas de alta energia também podem fraturar o colo femoral."],
        ],
    ],
    "ortopedia.tornozelo": [
        "5cc56175ce3c68a39063606289844f9e4d4ab207e9ee41e68c307e44f419c470",
        "Um atleta sofre inversão do pé em flexão plantar. Há dor localizada logo à frente do maléolo lateral. Qual ligamento do complexo lateral corresponde melhor ao local?",
        "O ligamento talofibular anterior liga a região anterior do maléolo lateral ao tálus e é frequentemente lesado nesse mecanismo.",
        [
            ["Talofibular anterior", "A posição do pé e a dor anterolateral combinam com o trajeto do ligamento."],
            ["Deltoide", "Esse conjunto ligamentar estabiliza a face medial do tornozelo."],
            ["Talofibular posterior", "O trajeto posterior não corresponde ao ponto de maior dor descrito."],
        ],
    ],
    "otorrino.surdez-subita": [
        "82a1f04d52e74f65e2fa0258b30112847f87cbd428064837db7801a1cd82a81e",
        "Na avaliação urgente de uma perda auditiva súbita, qual exame mede limiares por frequência e compara condução aérea e óssea?",
        "A audiometria tonal ajuda a quantificar a perda e a distinguir componentes condutivos e neurossensoriais. Sua solicitação deve acompanhar a avaliação especializada urgente.",
        [
            ["Audiometria tonal liminar", "O exame permite comparar limiares obtidos por diferentes vias de condução."],
            ["Otoscopia", "Examina o conduto e a membrana timpânica, sem medir os limiares auditivos."],
            ["Timpanometria", "Avalia propriedades mecânicas da orelha média. Não mede diretamente os limiares por condução óssea."],
        ],
    ],
    "otorrino.vppb": [
        "f2248aca142cab3f69e21ec228641a7d92c442b40d5b6c2bc8cec8035bea27f2",
        "Uma pessoa com vertigem posicional paroxística benigna pergunta por que mudar a posição da cabeça provoca vertigem. Na canalitíase, o que ocorre?",
        "Otocônias deslocadas do utrículo movimentam-se dentro de um canal semicircular e produzem um sinal vestibular inadequado ao movimento real.",
        [
            ["Partículas livres deslocam o líquido no canal semicircular", "O sinal de rotação se altera à medida que as partículas se movimentam com a gravidade."],
            ["Cerume desloca-se no conduto auditivo externo", "O cerume está fora do labirinto e não explica a canalitíase."],
            ["A cadeia de ossículos perde a mobilidade", "Os ossículos transmitem som pela orelha média. O mecanismo descrito envolve o sistema vestibular."],
        ],
    ],
    "pediatria.bronquiolite": [
        "19296ce39ee00c79680f68409beba9cd2a7c5d7477a75734989a1eddd0533a8c",
        "Um lactente com primeiro episódio de sibilância após coriza apresenta quadro típico de bronquiolite leve, sem achados focais. Qual o papel da radiografia de tórax?",
        "A avaliação da bronquiolite típica é predominantemente clínica. Achados radiológicos inespecíficos podem simular pneumonia e levar a tratamentos desnecessários.",
        [
            ["Reservar a imagem para situações selecionadas", "Na apresentação típica e leve, a radiografia de rotina acrescenta pouco à avaliação."],
            ["Pedir o exame para identificar o vírus causador", "A radiografia demonstra alterações anatômicas, sem identificação específica do agente viral."],
            ["Definir antibioticoterapia por qualquer opacidade", "Pequenas atelectasias e outras alterações da bronquiolite podem imitar consolidação bacteriana."],
        ],
    ],
    "pediatria.ictericia": [
        "6ff4749480787522df85a16dffb8d31a8d01f846213b3bf7681f5e48951bda4c",
        "Um recém-nascido apresenta pele amarelada. Dois examinadores discordam sobre a intensidade da icterícia. Qual dado permite comparar o caso com os limiares de tratamento?",
        "A inspeção auxilia a reconhecer icterícia. A interpretação exige bilirrubina medida por método apropriado e contextualizada pela idade pós-natal e gestacional.",
        [
            ["Bilirrubina medida e interpretada para a idade", "A medida objetiva permite aplicar os limiares adequados ao recém-nascido."],
            ["Extensão da cor amarela estimada por consenso", "Mesmo a concordância dos observadores não permite estimar com precisão a concentração de bilirrubina."],
            ["Bilirrubina comparada ao intervalo de referência de adultos", "Os valores mudam rapidamente nos primeiros dias de vida e exigem referências neonatais."],
        ],
    ],
    "pneumologia.asma": [
        "28917777238b88d8db8e945071ded6a038567c4d5d4065b73cffe4ea3e6c5a88",
        "Durante uma crise de asma, a expiração se torna prolongada. Qual mecanismo explica a alteração mais diretamente?",
        "Broncoconstrição, edema e secreções diminuem a luz brônquica e aumentam a resistência ao fluxo expiratório.",
        [
            ["Estreitamento variável das vias aéreas", "A saída do ar torna-se mais lenta com o aumento da resistência brônquica."],
            ["Fibrose intersticial difusa", "A fibrose produz principalmente um padrão restritivo com menor expansão pulmonar."],
            ["Perda isolada da força inspiratória", "Fraqueza muscular pode comprometer a ventilação, mas não explica a obstrução brônquica típica da crise."],
        ],
    ],
    "pneumologia.dpoc": [
        "e51fb2efc8dc9b08591aeb4f7ed32f59d25bf37f320d99df909c21d7fa36fe06",
        "Durante caminhada rápida, um paciente com DPOC inicia cada inspiração antes de terminar de esvaziar os pulmões. Que fenômeno ocorre?",
        "A limitação do fluxo expiratório e o tempo expiratório curto aumentam progressivamente o volume pulmonar ao final da expiração.",
        [
            ["Hiperinsuflação dinâmica", "O ar retido a cada ciclo reduz a capacidade inspiratória disponível durante o esforço."],
            ["Atelectasia por compressão", "Atelectasia implica perda de aeração de regiões pulmonares, diferente do acúmulo de ar descrito."],
            ["Redução do espaço morto anatômico", "O volume das vias de condução não define o ar aprisionado ao final de cada expiração."],
        ],
    ],
    "psiquiatria.depressao": [
        "08d18bd5e0f8db88d4e6b6f963a150a15d996695b82155821a4ce9536b6a99cf",
        "Um adulto com sintomas depressivos descreve, no passado, períodos de energia muito elevada, pouco sono sem cansaço e gastos incomuns. Qual hipótese precisa ser explorada?",
        "O histórico de possível mania ou hipomania modifica a avaliação de um episódio depressivo. Duração, mudança de comportamento e repercussão precisam ser caracterizadas.",
        [
            ["Transtorno bipolar", "O aumento episódico de energia com menor necessidade de sono justifica investigar fases de elevação do humor."],
            ["Depressão unipolar confirmada pelos sintomas atuais", "O estado atual, isoladamente, não define se houve episódios de mania ou hipomania."],
            ["Insônia primária como explicação de todo o quadro", "Menor necessidade de sono acompanhada de energia e impulsividade difere de dificuldade isolada para dormir."],
        ],
    ],
    "psiquiatria.toc": [
        "eaf2d7508ef2a44c0954e4642250717e0c26fc81521d2cb91aa3a0aacf678d59",
        "Em acompanhamento por TOC, uma pessoa enfrenta gradualmente situações temidas e aprende, com orientação, a não repetir o ritual de checagem. Qual abordagem está sendo usada?",
        "A exposição e prevenção de resposta trabalha a relação entre o estímulo temido e a execução de compulsões que aliviam a ansiedade no curto prazo.",
        [
            ["Exposição e prevenção de resposta", "O exercício combina contato planejado com o estímulo e redução da resposta compulsiva."],
            ["Evitação sistemática", "A evitação afastaria a pessoa da situação temida, ao contrário do exercício descrito."],
            ["Substituição da checagem por outro ritual", "Trocar de ritual mantém a estratégia de neutralização, em vez de prevenir a resposta compulsiva."],
        ],
    ],
    "reumatologia.ar": [
        "fc66349835e74ea62f82114b4da39958ed7b66c941d462fa1a93b4228566e731",
        "Em artrite reumatoide confirmada, a dor melhorou com analgésicos, mas a sinovite persiste. Qual é o objetivo específico de um medicamento modificador da doença?",
        "A inflamação sinovial mantida pode lesar osso e cartilagem. O controle da atividade da doença busca preservar função e estrutura articular.",
        [
            ["Reduzir a inflamação persistente e o dano articular", "A modificação do curso da doença vai além da percepção imediata de dor."],
            ["Produzir apenas alívio nas primeiras horas", "O alívio sintomático isolado não garante controle da sinovite e da progressão estrutural."],
            ["Negativar o fator reumatoide como meta principal", "A atividade é acompanhada clinicamente. O fator reumatoide pode continuar detectável apesar de melhora."],
        ],
    ],
    "reumatologia.gota": [
        "2d05c3dada692c508c21180b3aa7363fe0ae31513173abced6b55c9ae344d3fd",
        "Uma pessoa com quadro sugestivo de gota apresenta uricemia dentro da referência durante a crise. Como interpretar o achado?",
        "A uricemia pode cair durante a crise. Quando a suspeita persiste, a equipe pode repetir a dosagem após a resolução e pesquisar cristais se houver dúvida.",
        [
            ["A gota continua possível", "O valor sérico no momento da crise não revela diretamente a presença de cristais na articulação."],
            ["A gota fica descartada", "Cristais de urato podem estar depositados mesmo sem elevação sérica naquele momento."],
            ["O resultado confirma depósito de pirofosfato de cálcio", "Uma uricemia normal não identifica a composição dos cristais sinoviais."],
        ],
    ],
    "urologia.hematuria": [
        "be57ae875cec43fd7186881f14084c008d7d279ae9ee9d8c617ea9ac2a42006e",
        "Uma fita urinária de rotina é positiva para sangue em uma pessoa sem alteração visível na urina. Qual exame confirma se há hemácias nessa amostra?",
        "A fita reage ao heme e também pode ser positiva com pigmentos livres. A microscopia demonstra e permite quantificar as hemácias.",
        [
            ["Microscopia urinária em amostra adequadamente colhida", "A visualização de hemácias permite confirmar a presença de sangue microscópico."],
            ["Repetição da fita com outra marca", "A repetição pode reproduzir a reação ao heme sem identificar células intactas."],
            ["Dosagem de creatinina sérica", "A creatinina ajuda a avaliar função renal, mas não detecta hemácias na urina."],
        ],
    ],
    "urologia.torcao": [
        "f91c05d2fed87e13019a95cf219ecdb7bfce0f8ada8f64bed55c7362ac45c0d7",
        "Na torção testicular, por que o testículo pode ficar edemaciado antes de cessar completamente o fluxo arterial?",
        "A torção do cordão prejudica inicialmente o retorno venoso. A congestão e a elevação da pressão local agravam a redução do fluxo arterial. A suspeita é uma emergência.",
        [
            ["Obstrução precoce da drenagem venosa", "O sangue que ainda chega pela artéria encontra dificuldade para sair pelas veias comprimidas."],
            ["Aumento isolado da produção de testosterona", "A secreção hormonal não explica a congestão aguda associada à torção do cordão."],
            ["Obstrução isolada do ducto deferente", "O ducto conduz espermatozoides e não é responsável pela drenagem venosa do testículo."],
        ],
    ],
}
