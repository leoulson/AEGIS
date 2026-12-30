"""Educational items pending review. Card digest, then correct option first."""

QUESTIONS = {
    "cardiologia.fibrilacao-atrial": [
        "ff06eefafc2d10f24f929c4910dd302e2c4e5cc66dadd2d505a6b7f2e0eb78e2",
        [
            [
                "Dois pontos, com risco ainda presente",
                "A idade de 68 anos e a hipertensão somam um ponto cada. O ritmo atual não apaga a FA documentada."
            ],
            [
                "Um ponto, apenas pela hipertensão",
                "A idade entre 65 e 74 anos também pontua nesse escore."
            ],
            [
                "Dois pontos, com risco anulado pelo ECG",
                "O ECG sinusal de hoje não elimina o risco associado à FA paroxística."
            ]
        ]
    ],
    "cardiologia.hipertensao": [
        "87ff6793d1ef203d867cf3a9701d4ad936d592e2a718167c2643ed621560c2d1",
        [
            [
                "Hipertensão do avental branco",
                "As médias estão elevadas no consultório e abaixo de 130/80 mmHg na MAPA de 24 horas."
            ],
            [
                "Hipertensão sustentada",
                "Esse padrão exigiria elevação da pressão também fora do consultório."
            ],
            [
                "Pressão normal nos dois ambientes",
                "As médias de 148/94 mmHg nas consultas são elevadas."
            ]
        ]
    ],
    "dermatologia.escabiose": [
        "8c9e76edb4fe77cefb21b847fb2aafdae6b0b1b96b21e58d54e2330e47fbbf05",
        [
            [
                "A infestação pode preceder o prurido",
                "Os sintomas iniciais podem demorar. Avaliar os contatos em conjunto ajuda a interromper a transmissão."
            ],
            [
                "O prurido sempre começa logo após o contato",
                "Pode haver um intervalo sem sintomas na primeira infestação."
            ],
            [
                "Todos os moradores já têm diagnóstico confirmado",
                "O compartilhamento do ambiente indica exposição possível, sem comprovar infestação em cada contato."
            ]
        ]
    ],
    "emergencia.monoxido-carbono": [
        "0fc08ec1d489de5e76fbdaa5211e3caf5ec808cfaeb717c218f65eb48845bce3",
        [
            [
                "Não. O aparelho pode indicar valor normal",
                "O oxímetro convencional não distingue bem a carboxiemoglobina. A exposição e os sintomas exigem saída para local seguro e socorro imediato."
            ],
            [
                "Sim. A leitura exclui carboxiemoglobina",
                "A oximetria convencional não identifica essa alteração com segurança."
            ],
            [
                "Sim. A leitura descarta exposição nos dois",
                "O resultado de uma pessoa não exclui intoxicação em nenhuma delas. Ambas tiveram sintomas após exposição comum."
            ]
        ]
    ],
    "emergencia.sepse": [
        "f05c7b55431f9e4ce0dba25e1d5e20d93d01790009b4c2ef825e85894e4f5a37",
        [
            [
                "Confusão e redução da diurese",
                "Durante uma infecção, essas alterações sugerem disfunção de órgãos e exigem avaliação hospitalar urgente."
            ],
            [
                "A temperatura normal por si só",
                "A temperatura atual não define a gravidade. A mudança neurológica e a queda da diurese são os alertas."
            ],
            [
                "Apenas a localização urinária da infecção",
                "A urgência decorre dos novos sinais de possível disfunção de órgãos."
            ]
        ]
    ],
    "endocrinologia.hipertireoidismo": [
        "d64f6334e490ed16ed20a453f4ca0420a0b139ca22229e2e6772a241b068ea91",
        [
            [
                "Não. Sugere liberação de hormônio armazenado",
                "Dor cervical após quadro viral e baixa captação favorecem tireoidite destrutiva."
            ],
            [
                "Sim. T4 livre alto comprova maior síntese",
                "O hormônio circulante também pode vir da liberação de reservas da tireoide."
            ],
            [
                "Sim. A baixa captação indica maior produção",
                "Nesse contexto, a baixa captação favorece um mecanismo destrutivo."
            ]
        ]
    ],
    "endocrinologia.hipotireoidismo": [
        "b76415596a353a197041b0ba5e81e12bbb3cf9d934e928ab66d445208b569cad",
        [
            [
                "Não. É possível hipotireoidismo central",
                "Após cirurgia hipofisária, um TSH na faixa habitual pode ser inadequado diante do T4 livre baixo."
            ],
            [
                "Sim. Basta o TSH dentro da faixa",
                "A cirurgia de hipófise torna essencial interpretar o TSH em conjunto com o T4 livre."
            ],
            [
                "Não. O resultado confirma origem tireoidiana",
                "O antecedente e a resposta do TSH levantam suspeita de alteração central. A causa ainda precisa de investigação."
            ]
        ]
    ],
    "gastroenterologia.celiaca": [
        "48c32c02444cc8c61d5fc9bcca519c7e2e136de8f42a1113e3f1ae7ea7e86266",
        [
            [
                "Não. A IgA baixa pode mascarar a doença",
                "O teste depende de IgA. A deficiência reduz sua sensibilidade e justifica considerar testes apropriados com IgG."
            ],
            [
                "Sim. A IgA total não interfere no teste",
                "Uma quantidade muito baixa dessa imunoglobulina limita a interpretação do resultado negativo."
            ],
            [
                "Não. A anemia já confirma doença celíaca",
                "A anemia recorrente motiva a investigação, mas não estabelece a causa."
            ]
        ]
    ],
    "gastroenterologia.ulcera": [
        "fa33199c64314619d481ac1b2d37e94cd8cf114593f1548263d67aa5e16269a7",
        [
            [
                "É preciso verificar infecção ativa",
                "Anticorpos podem persistir após a erradicação. O teste de controle precisa ser feito no intervalo adequado."
            ],
            [
                "Sim. A sorologia positiva confirma persistência",
                "Anticorpos detectáveis podem refletir uma infecção já erradicada."
            ],
            [
                "Não. O alívio da dor comprova cura",
                "A evolução da dor não confirma a eliminação da bactéria."
            ]
        ]
    ],
    "geriatria.delirium": [
        "75e4e0506f7e53dd108d8a62383c93c7ec1ade4408ba888e249d0d87316704ea",
        [
            [
                "Delirium hipoativo",
                "O início agudo, a oscilação da atenção e a redução da atividade sustentam essa hipótese."
            ],
            [
                "Progressão habitual da demência",
                "O declínio crônico isolado não explica bem uma mudança tão rápida e flutuante."
            ],
            [
                "Envelhecimento habitual",
                "A perda súbita da capacidade de acompanhar uma conversa exige investigação."
            ]
        ]
    ],
    "geriatria.fragilidade": [
        "35fa7ee4bb585a352addba9ba94b1557141103fc3bc243c316cfd4ac660dc20b",
        [
            [
                "Fragilidade",
                "Três componentes atendem ao critério do fenótipo de Fried."
            ],
            [
                "Pré-fragilidade",
                "Esse estado intermediário corresponde a um ou dois componentes."
            ],
            [
                "Robustez",
                "Esse resultado exige ausência dos cinco componentes no modelo de Fried."
            ]
        ]
    ],
    "geriatria.polifarmacia": [
        "e68ae1d014ff377bd12067c8898f3ae40fe9f0ce51aa118cae1c20d0351c3787",
        [
            [
                "Conferir receitas, embalagens e uso real",
                "A reconciliação identifica divergências que precisam ser esclarecidas com a equipe."
            ],
            [
                "Considerar apenas a receita mais recente",
                "A data da receita não esclarece o que está sendo usado nem quais mudanças foram intencionais."
            ],
            [
                "Classificar a adequação só pelo total de itens",
                "A contagem ignora indicações, efeitos adversos e possíveis duplicidades."
            ]
        ]
    ],
    "geriatria.quedas": [
        "e4ff4d7098230544e5043830d71bd864e89379a790bd52385048538bfb425d62",
        [
            [
                "Avaliar marcha, pressão, medicamentos e ambiente",
                "A recorrência justifica examinar em conjunto os fatores modificáveis."
            ],
            [
                "Avaliar somente os obstáculos da casa",
                "O local das quedas não exclui alterações de equilíbrio ou de pressão."
            ],
            [
                "Aguardar uma queda com lesão",
                "Duas quedas no último ano já justificam avaliação abrangente."
            ]
        ]
    ],
    "geriatria.sarcopenia": [
        "811a69ba9a61336f5a4e0ae16f45bfc04a327e9e5ec6b22c48e8aa3bfa2811f2",
        [
            [
                "Sarcopenia provável",
                "A baixa força permite essa classificação enquanto falta a avaliação muscular complementar."
            ],
            [
                "Sarcopenia confirmada",
                "A confirmação exige também baixa quantidade ou qualidade muscular."
            ],
            [
                "Sarcopenia grave",
                "A marcha lenta contribui para graduar a gravidade somente após a confirmação diagnóstica."
            ]
        ]
    ],
    "ginecologia.ectopica": [
        "c2063f601953c87acdd1045c73098485a1f50542e254c2374ace49bfd73a1498",
        [
            [
                "Não. A localização da gestação segue indefinida",
                "Com teste positivo e ultrassom inconclusivo, é preciso acompanhar a evolução e manter a hipótese de gestação ectópica."
            ],
            [
                "Sim. A ausência de imagem no útero confirma aborto",
                "O exame inicial não demonstrou onde a gestação se desenvolveu nem seu desfecho."
            ],
            [
                "Não. A gravidez ectópica está confirmada",
                "O ultrassom também não identificou gestação fora do útero. Essa hipótese ainda precisa ser investigada."
            ]
        ]
    ],
    "ginecologia.sop": [
        "67dd3f81300f4e0260d590211734e82bedb2ddedc091dbe369db013377e1cb71",
        [
            [
                "Sim. Há dois critérios na adulta",
                "Disfunção ovulatória e hiperandrogenismo podem preencher os critérios após excluir outras causas."
            ],
            [
                "Não. A morfologia policística é obrigatória",
                "O aspecto dos ovários pode ser dispensável quando os outros dois critérios estão presentes."
            ],
            [
                "Não. São necessários os três critérios juntos",
                "Na adulta descrita, dois critérios já bastam após a exclusão de outras causas."
            ]
        ]
    ],
    "hematologia.hemolise": [
        "7d8424e228ddeebd5180dabc32f07ea3127544abe388b45899640bf04df8793c",
        [
            [
                "Não. Esferócitos também ocorrem em causas hereditárias",
                "Os achados apoiam hemólise. O teste direto de antiglobulina ajuda a investigar a participação imune."
            ],
            [
                "Sim. Esferócitos são exclusivos de hemólise imune",
                "A mesma forma celular pode aparecer em doenças hereditárias."
            ],
            [
                "Não. Esferócitos excluem hemólise imune",
                "A morfologia é compatível com mais de uma causa e não exclui a hipótese imune."
            ]
        ]
    ],
    "hematologia.pti": [
        "407a5eda0cb9fb2394f80aaf17d2c3b7829d714b5fc8ea954b45ddf5bee6a1d5",
        [
            [
                "Não. É preciso confirmar a contagem",
                "Os agregados podem produzir uma contagem falsamente baixa. O laboratório pode repetir a análise com outro anticoagulante."
            ],
            [
                "Sim. Os agregados comprovam origem imune",
                "Agregados podem interferir na contagem sem demonstrar destruição imune das plaquetas."
            ],
            [
                "Não. A ausência de sangramento exclui plaquetopenia",
                "A ausência de sangramento não resolve a dúvida sobre a contagem verdadeira."
            ]
        ]
    ],
    "infectologia.hiv": [
        "e1660ff46b0adf9d148959269a4768f757e270289f5c6364a7b75e75761240e9",
        [
            [
                "Não. Avaliar a PEP imediatamente",
                "O autoteste precoce não exclui infecção recente. Esperar pode ultrapassar o prazo de 72 horas para iniciar a profilaxia se indicada."
            ],
            [
                "Sim. O autoteste já exclui infecção recente",
                "Com apenas 18 horas desde a exposição, o resultado negativo não permite essa conclusão."
            ],
            [
                "Sim. A decisão depende de um teste positivo",
                "A avaliação da profilaxia considera a exposição e o tempo decorrido. Esperar pela positivação pode inviabilizá-la."
            ]
        ]
    ],
    "infectologia.tuberculose": [
        "834e71bbd469d09514331a901733c8efed4f19841103946900c332286aae8ca4",
        [
            [
                "Investigar tuberculose ativa agora",
                "Em quem vive com HIV, mesmo tosse breve merece atenção. O contato e os sintomas reforçam a suspeita de doença ativa."
            ],
            [
                "Aguardar três semanas completas de tosse",
                "A duração curta da tosse não justifica adiar a investigação diante desse conjunto de sinais."
            ],
            [
                "Iniciar prevenção apenas pela prova positiva",
                "A prova indica resposta imune. É preciso afastar doença ativa antes de considerar prevenção."
            ]
        ]
    ],
    "mfc.atividade-fisica": [
        "aaea85f917f98eefca5a9658139d1e6758307ab37b1b1237bae362f3396322c8",
        [
            [
                "Somam 80 minutos, abaixo da meta semanal",
                "Os dois períodos diários contam e ainda há espaço para progressão."
            ],
            [
                "Somam zero porque duram menos de dez minutos",
                "A orientação de 2020 admite períodos curtos, sem duração mínima por sessão."
            ],
            [
                "Já atingem a meta de atividade moderada",
                "O limite inferior da faixa semanal para intensidade moderada é de 150 minutos."
            ]
        ]
    ],
    "mfc.continuidade": [
        "6fa25d93b51380f44df773652d7d2c049a3edac03975793bac0216b84774c7f4",
        [
            [
                "Definir quem verá o resultado e combinar contato",
                "O plano conecta os serviços e evita que um resultado fique sem acompanhamento."
            ],
            [
                "Aguardar a consulta especializada sem contato",
                "O intervalo pode deixar o exame pendente sem responsável pela revisão."
            ],
            [
                "Apenas arquivar o resumo de alta",
                "O registro é útil, mas ainda falta definir a revisão do exame e a comunicação ao paciente."
            ]
        ]
    ],
    "mfc.decisao-compartilhada": [
        "86a0eb1b3a769963f31e53a48c56862431e3ceab10f4ae6bbd927d4a1169a9d9",
        [
            [
                "1 ponto percentual",
                "A diferença absoluta é de um evento a menos em 100 pessoas no mesmo período."
            ],
            [
                "25 pontos percentuais",
                "Dividir a diferença pelo risco inicial produz uma redução relativa de 25%."
            ],
            [
                "3 pontos percentuais",
                "Três em 100 é o risco com a intervenção, não a diferença entre as opções."
            ]
        ]
    ],
    "mfc.multimorbidade": [
        "29b8eacde4baa00e957e2f2c5d61b2c98f14914e47c81e555d2b6242d738887c",
        [
            [
                "Rever prioridades e coordenar os retornos",
                "O conflito de horários é uma barreira concreta que pede um plano integrado."
            ],
            [
                "Repetir separadamente o plano de cada serviço",
                "A repetição mantém o conflito que dificulta comparecer."
            ],
            [
                "Atribuir as faltas à falta de interesse",
                "A paciente relatou um obstáculo ligado ao trabalho que precisa ser considerado."
            ]
        ]
    ],
    "mfc.tabagismo": [
        "f0ebb5c440f8e8376668c5fdc88aa7cbc467c353797d7b398fec106c992f3294",
        [
            [
                "Explorar o gatilho e combinar apoio e retorno",
                "A nova tentativa pode aproveitar a experiência anterior e prever estratégias para a vontade de fumar."
            ],
            [
                "Adiar a conversa até ele parar sozinho",
                "O interesse atual permite oferecer ajuda já na consulta."
            ],
            [
                "Limitar a consulta à lista de danos do cigarro",
                "Informar riscos deixa sem resposta a dificuldade concreta após o almoço."
            ]
        ]
    ],
    "nefrologia.hipercalemia": [
        "86da1cc2d4174d3ae1512706c79da0f4684af75ad63faab0e68a1eb2c234276a",
        [
            [
                "Não. O potássio sérico pode cair temporariamente",
                "A redistribuição pode reduzir a concentração no sangue sem remover o excesso corporal. É preciso reavaliar o potássio."
            ],
            [
                "Sim. A queda comprova eliminação pelos rins",
                "A concentração sérica isolada não demonstra quanto potássio foi eliminado."
            ],
            [
                "Sim. A melhora comprova normalização do estoque",
                "Após redistribuição, a quantidade total no organismo pode continuar elevada."
            ]
        ]
    ],
    "nefrologia.lra": [
        "af9d5a5d81088a85f1b6a6d22ca3c41093d2717abd79c736374918443673670f",
        [
            [
                "Sim. A creatinina aumentou 0,4 mg/dL em 36 horas",
                "A variação nesse intervalo atende ao critério de creatinina para lesão renal aguda. A causa ainda precisa ser investigada."
            ],
            [
                "Não. Seria obrigatória a redução da diurese",
                "Pode haver lesão renal aguda com volume urinário preservado."
            ],
            [
                "Não. É preciso esperar completar 48 horas",
                "A elevação já ocorreu dentro do intervalo de 48 horas considerado pelo critério."
            ]
        ]
    ],
    "neurologia.alzheimer": [
        "4dde8a6133b2724dc9d7f70177b0adb81355873e2ac61b4b3e70435bacfa9a3d",
        [
            [
                "Não. Suspeitar de delirium sobreposto",
                "A mudança em dois dias e a atenção flutuante exigem avaliação urgente de causas potencialmente tratáveis."
            ],
            [
                "Sim. O declínio prévio explica toda a mudança",
                "O curso de anos difere da alteração aguda da atenção e do comportamento."
            ],
            [
                "Sim. A alternância de sonolência e agitação é tranquilizadora",
                "A flutuação recente reforça a suspeita de delirium e aumenta a necessidade de avaliação."
            ]
        ]
    ],
    "neurologia.parkinson": [
        "23d1b464a661f301194bcf191fe630b81c3dd80b7792fecddb06490d6dd326ff",
        [
            [
                "Não. Há indícios de bradicinesia e rigidez",
                "A perda progressiva de amplitude durante a repetição sugere bradicinesia. Com rigidez, o quadro permite considerar parkinsonismo."
            ],
            [
                "Sim. O tremor é indispensável",
                "Bradicinesia e rigidez podem sustentar a suspeita mesmo sem tremor."
            ],
            [
                "Não. A causa já é doença de Parkinson confirmada",
                "Reconhecer a síndrome ainda exige investigar a causa, incluindo medicamentos e sinais atípicos."
            ]
        ]
    ],
    "oftalmologia.descolamento-retina": [
        "2d1d1747943e718e16365734d844dec6f1bfb1fe987ea78269298e4161004b7e",
        [
            [
                "Procurar emergência oftalmológica agora",
                "Flashes, novos pontos móveis e faixa escura sugerem ruptura ou descolamento da retina, mesmo com visão central útil."
            ],
            [
                "Aguardar dificuldade para ler",
                "A preservação da leitura não exclui alteração retiniana periférica importante."
            ],
            [
                "Agendar apenas revisão do grau dos óculos",
                "A mudança súbita do campo visual associada a flashes exige exame imediato da retina."
            ]
        ]
    ],
    "oftalmologia.glaucoma": [
        "fbd6ad67af8e9d8cb7736dbdbcbae0338a13244030b5e4020d96b6c354e7cb02",
        [
            [
                "Não. É preciso avaliar nervo óptico e campo visual",
                "O glaucoma pode ocorrer com pressão na faixa habitual. A perda periférica progressiva merece investigação."
            ],
            [
                "Sim. Uma pressão normal exclui glaucoma",
                "Uma única medida normal não descarta a doença."
            ],
            [
                "Não. A história familiar já confirma glaucoma",
                "O antecedente familiar reforça a suspeita, mas a confirmação exige avaliação ocular."
            ]
        ]
    ],
    "ortopedia.lca": [
        "8868be19d7069c27e9520662f9a211b917670336ca9be9001682fea43e23ec84",
        [
            [
                "Não. É preciso avaliar o ligamento",
                "O estalo ao frear e o inchaço precoce justificam exame clínico dirigido e, conforme os achados, ressonância."
            ],
            [
                "Sim. A radiografia demonstra integridade do LCA",
                "A radiografia mostra principalmente estruturas ósseas e pode ser normal em uma lesão ligamentar."
            ],
            [
                "Não. O estalo já confirma ruptura completa",
                "O mecanismo e o edema levantam suspeita, mas não definem sozinhos a extensão da lesão."
            ]
        ]
    ],
    "ortopedia.tornozelo": [
        "5cc56175ce3c68a39063606289844f9e4d4ab207e9ee41e68c307e44f419c470",
        [
            [
                "Não. Avaliar estabilidade, força e equilíbrio",
                "O falseio ao mudar de direção revela uma dificuldade que pode passar despercebida na marcha em linha reta."
            ],
            [
                "Sim. A marcha sem dor demonstra estabilidade lateral",
                "Caminhar em linha reta exige menos controle lateral que mudar de direção durante a partida."
            ],
            [
                "Sim. A ausência de dor basta para o retorno",
                "A dor melhorou, mas a sensação de falha ainda indica limitação funcional."
            ]
        ]
    ],
    "otorrino.epistaxe": [
        "a8b67e37da211dd66a83f52f568c6aaf5151a6063cc0f5721da27a71bc1b609a",
        [
            [
                "Inclinar para a frente e apertar a parte macia",
                "A compressão contínua da porção inferior do nariz favorece o controle local."
            ],
            [
                "Comprimir apenas a ponte óssea nasal",
                "A pressão nessa região não comprime adequadamente a porção inferior do nariz."
            ],
            [
                "Soltar a compressão a cada poucos segundos",
                "Interrupções frequentes impedem manter a pressão pelo tempo recomendado."
            ]
        ]
    ],
    "otorrino.otite-externa": [
        "41ec1b05514be62a6b9d4911a3e62bc596c9705a91f0fbf4acb0f1e3819f4dd8",
        [
            [
                "Terapia tópica e controle da dor",
                "Na doença limitada ao canal, a terapia local é a primeira escolha e a dor também precisa de atenção."
            ],
            [
                "Antibiótico sistêmico de rotina",
                "O caso não apresenta extensão da infecção nem fatores de risco que justifiquem essa escolha inicial."
            ],
            [
                "Apenas cuidados para manter o ouvido seco",
                "Evitar umidade é útil, mas o quadro agudo também requer tratamento local e controle da dor."
            ]
        ]
    ],
    "otorrino.rinite": [
        "54804c2395e0e85dd99bb134c7c90809e8b77722f67211c233ec97e8d37b868e",
        [
            [
                "Rinite alérgica",
                "O prurido nasal e ocular com início rápido após exposição repetida favorece uma reação alérgica."
            ],
            [
                "Resfriados virais sucessivos",
                "O reaparecimento em minutos a cada visita é pouco compatível com infecções sucessivas."
            ],
            [
                "Rinite por mudanças de temperatura",
                "O relato destaca exposição ambiental repetida com coceira ocular e não descreve variação térmica."
            ]
        ]
    ],
    "otorrino.surdez-subita": [
        "82a1f04d52e74f65e2fa0258b30112847f87cbd428064837db7801a1cd82a81e",
        [
            [
                "Avaliação imediata e audiometria urgente",
                "O início súbito com otoscopia normal exige investigar rapidamente uma possível perda neurossensorial."
            ],
            [
                "Observar por semanas antes de investigar",
                "O atraso pode reduzir a chance de benefício das opções terapêuticas iniciais."
            ],
            [
                "Atribuir a perda a um tampão de cerume",
                "A otoscopia não identificou obstrução que explique a perda."
            ]
        ]
    ],
    "otorrino.vppb": [
        "f2248aca142cab3f69e21ec228641a7d92c442b40d5b6c2bc8cec8035bea27f2",
        [
            [
                "Reposicionamento pela manobra de Epley",
                "A sequência de posições permite que as partículas saiam do canal posterior."
            ],
            [
                "Supressor vestibular de uso contínuo",
                "O medicamento não reposiciona os cristais. A diretriz desaconselha seu uso rotineiro nessa condição."
            ],
            [
                "Repetir o teste de Dix-Hallpike como tratamento",
                "A finalidade do teste é provocar e caracterizar o nistagmo para localizar o canal afetado."
            ]
        ]
    ],
    "pediatria.febre": [
        "10823099fa1c773fb00e344480b627b7c88468cec9b1a085428c068940bb8396",
        [
            [
                "Não. O bebê precisa de avaliação imediata",
                "Com sete semanas de vida, a temperatura de 38,1 °C exige avaliação mesmo após melhora aparente."
            ],
            [
                "Sim. Voltar a mamar elimina o risco",
                "A melhora da alimentação não invalida a febre medida nessa idade."
            ],
            [
                "Sim. Só uma nova febre justificaria avaliação",
                "O episódio já documentado é suficiente para indicar avaliação imediata."
            ]
        ]
    ],
    "pediatria.ictericia": [
        "6ff4749480787522df85a16dffb8d31a8d01f846213b3bf7681f5e48951bda4c",
        [
            [
                "Não. A idade em horas muda a interpretação",
                "A idade gestacional também importa. A icterícia nas primeiras 24 horas merece atenção especial."
            ],
            [
                "Sim. Valores iguais sempre têm o mesmo significado",
                "O momento após o nascimento altera a interpretação do valor de bilirrubina."
            ],
            [
                "Sim. A idade gestacional é o único dado necessário",
                "Mesmo com a mesma idade gestacional, é preciso considerar as horas de vida."
            ]
        ]
    ],
    "pneumologia.dpoc": [
        "e51fb2efc8dc9b08591aeb4f7ed32f59d25bf37f320d99df909c21d7fa36fe06",
        [
            [
                "Não. A relação após broncodilatador é 0,76",
                "O resultado após broncodilatador fica acima do limiar de obstrução persistente usado pelo GOLD."
            ],
            [
                "Sim. Basta a relação inicial de 0,65",
                "A relação antes do broncodilatador, isoladamente, não comprova obstrução persistente."
            ],
            [
                "Sim. A exposição e a dispneia confirmam DPOC",
                "A história motiva a investigação, mas o exame atual não preenche o critério espirométrico."
            ]
        ]
    ],
    "pneumologia.embolia-pulmonar": [
        "c7bbb692a061d186875738f3b5206087a5fedc35f6e6fd2e02ea09c3b2794505",
        [
            [
                "Não. A elevação após cirurgia é inespecífica",
                "O risco e a dispneia súbita justificam investigação urgente com avaliação da probabilidade clínica e imagem apropriada."
            ],
            [
                "Sim. O dímero D elevado confirma embolia",
                "No pós-operatório, o marcador pode estar elevado sem que haja embolia pulmonar."
            ],
            [
                "Não. A cirurgia explica o resultado e exclui embolia",
                "A cirurgia também aumenta o risco de trombose. A hipótese precisa ser investigada com urgência."
            ]
        ]
    ],
    "psiquiatria.bipolar": [
        "982c69c4c453534200a8ff1041498728aaf4c843db89930627dd907e623d0360",
        [
            [
                "Pouca necessidade de sono com energia aumentada",
                "Dormir pouco sem cansaço, iniciar projetos e mudar o padrão de gastos justificam investigar um episódio de humor."
            ],
            [
                "Apenas a quantidade de horas dormidas",
                "Dormir poucas horas, isoladamente, não distingue insônia de menor necessidade de sono."
            ],
            [
                "Apenas o valor dos gastos",
                "O dado relevante é a mudança de comportamento associada à energia e à menor necessidade de sono."
            ]
        ]
    ],
    "psiquiatria.toc": [
        "eaf2d7508ef2a44c0954e4642250717e0c26fc81521d2cb91aa3a0aacf678d59",
        [
            [
                "Não. Atos mentais podem ser compulsões",
                "A repetição mental para neutralizar pensamentos e os atrasos diários tornam importante avaliar a função e o impacto do ritual."
            ],
            [
                "Sim. Toda compulsão precisa ser observável",
                "Rituais podem ocorrer de forma inteiramente mental."
            ],
            [
                "Sim. A repetição mental é sempre uma obsessão",
                "O pensamento indesejado e o ato de repetir frases para neutralizá-lo têm funções diferentes."
            ]
        ]
    ],
    "reumatologia.artrose": [
        "b6814d6ab9b39a0b5a3d06baf392166bfc8ace3fd289ae734acfc9ae854e6cc6",
        [
            [
                "Não. Avaliar dor, mobilidade e atividades",
                "A capacidade funcional depende de como a pessoa se movimenta e realiza tarefas no dia a dia."
            ],
            [
                "Sim. Alterações extensas sempre indicam incapacidade grave",
                "A pessoa mantém suas atividades apesar das alterações radiográficas importantes."
            ],
            [
                "Não. Manter as atividades exclui qualquer limitação",
                "É preciso perguntar sobre dor e dificuldade para cumprir as tarefas, mesmo quando a rotina é mantida."
            ]
        ]
    ],
    "urologia.hematuria": [
        "be57ae875cec43fd7186881f14084c008d7d279ae9ee9d8c617ea9ac2a42006e",
        [
            [
                "Buscar avaliação médica urgente",
                "Um episódio de sangue visível já justifica investigação, mesmo se a cor voltou ao normal."
            ],
            [
                "Aguardar um episódio doloroso",
                "Doenças urológicas importantes podem cursar com sangramento indolor."
            ],
            [
                "Presumir infecção urinária",
                "A cor da urina sozinha não identifica uma infecção nem esclarece a origem do sangue."
            ]
        ]
    ],
    "urologia.hpb": [
        "84566d6d2d0639b4806e5039e2d0156aff60c021816fc506440c864cca29c324",
        [
            [
                "Sintomas pelo IPSS e impacto diário",
                "A escala quantifica queixas e permite comparar a evolução ao longo do tempo."
            ],
            [
                "Apenas o volume da próstata",
                "O grau de aumento anatômico e o incômodo podem divergir."
            ],
            [
                "Apenas a idade do paciente",
                "A idade se associa à HPB, mas não quantifica a limitação atual."
            ]
        ]
    ],
    "urologia.incontinencia": [
        "b7702186f6eb4daf5a1de4dc3d7496cea6ac6b7bc7940c46d0f4af118c7f1fe7",
        [
            [
                "Incontinência de esforço",
                "Tosse e corrida aumentam a pressão abdominal e coincidem com os escapes."
            ],
            [
                "Incontinência de urgência",
                "Seria esperada vontade súbita e difícil de adiar associada às perdas."
            ],
            [
                "Incontinência mista",
                "O padrão misto reúne perdas por esforço e perdas associadas à urgência."
            ]
        ]
    ],
    "urologia.retencao": [
        "ca853e7cdb8ddc8c8618513d3aae78ec3a5ef79d3e8c4a70878974118af68e40",
        [
            [
                "Avaliação e drenagem de emergência",
                "A distensão dolorosa com incapacidade de urinar indica provável retenção aguda."
            ],
            [
                "Diário miccional por vários dias",
                "Um diário pode ajudar em queixas crônicas. Aqui é preciso aliviar a distensão sem demora."
            ],
            [
                "Apenas rever a medicação no retorno",
                "A revisão pode identificar fatores precipitantes, mas a retenção exige atendimento imediato."
            ]
        ]
    ],
    "urologia.torcao": [
        "f91c05d2fed87e13019a95cf219ecdb7bfce0f8ada8f64bed55c7362ac45c0d7",
        [
            [
                "Acionar a equipe cirúrgica imediatamente",
                "A probabilidade clínica é alta e a isquemia pode causar dano irreversível."
            ],
            [
                "Esperar pelo Doppler antes de encaminhar",
                "O Doppler ajuda em casos duvidosos. A espera aqui atrasaria uma avaliação urgente."
            ],
            [
                "Investigar primeiro epididimite em ambulatório",
                "O início abrupto e a posição anormal do testículo tornam prioritária a exclusão de torção."
            ]
        ]
    ]
}
