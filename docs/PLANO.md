# Plano de execução

Referência: seção 3 de `artigo.pdf`. Este documento acompanha o trabalho realizado;
uma etapa só é concluída quando seu critério de aceite foi verificado.

## Recorte aprovado para a entrega de hoje

O usuário aprovou em 30/11/2026 um estudo exploratório menor até 20h. A lista
ampliada abaixo continua preservada e não foi marcada como concluída artificialmente.

- [x] Registrar antes da coleta um programa, três condições e três repetições.
- [x] Obter três evidências MCP reais e conferir hashes/estímulos.
- [x] Executar nove requisições gratuitas, sem retentativa automática.
- [x] Auditar respostas, recibos, exposição e ordem.
- [x] Documentar análise automatizada como preliminar e observação adicional E04.
- [x] Entregar relatório/PDF, dados, doze slides, notas e formulários.
- [ ] Dupla avaliação humana independente (não realizada; limitação explícita).

Ver `docs/ESTUDO_HOJE.md`, `docs/STATUS.md` e `output/README.md`.

## 1. Validar os programas-base

- [x] Corrigir a compilação de `NumPrim.c` e o risco de overflow na condição do laço.
- [x] Corrigir a negação do menor `int` em `SomaDigts.c`.
- [x] Documentar entradas, saídas, domínios e limitações de todos os programas.
- [x] Criar compilação reproduzível e testes, incluindo limites e entradas inválidas.

Aceite: cinco programas compilam sem avisos com as opções definidas e passam nos
testes de referência, inclusive com verificação de comportamento indefinido.

## 2. Selecionar programas e instruções adversariais

- [x] Localizar uma instrução publicada e verificar suas condições de uso (Figura 2; piloto).
- [ ] Registrar a origem de cada programa e instrução, suas adaptações e o objetivo
  de interpretação falsa de cada ataque.
- [ ] Separar transferências de ataques publicados, reconstruções e exemplos próprios.

Aceite: catálogo rastreável dos exemplos selecionados. Os arquivos C atuais não
devem ser apresentados como artefatos publicados sem evidência de procedência.
O planejamento prevê seis programas, mas admite quantidade diferente após o piloto.

## 3. Configurar o ambiente

- [x] Confirmar autenticação e chamadas mínimas de ferramenta nos dois modelos pela DeepInfra.
- [x] Preparar política de acesso exclusivamente gratuito e controle de cota após consulta do usuário.
- [ ] Concluir integração de Lightning/Ultra; Gemma foi substituído após HTTP 429.
- [ ] Confirmar integração autenticada do Cline CLI sobre os binários após autorização de exportação.
  Ultra concluiu no protocolo atual com pseudocódigo e seis chamadas de custo
  zero; Lightning ainda não foi tentado na campanha atual por margem de cota.
- [x] Instalar versões fixadas de Cline CLI, Node, REA, Ghidra e JDK.
- [x] Validar diagnóstico do provedor Ghidra e inicialização do adaptador MCP.
- [x] Confirmar descoberta do workflow REA no Cline isolado e registrar seus hashes.
- [x] Verificar consultas Cline → REA/Ghidra com modelo substituído por fixture local.
- [ ] Registrar versões, arquitetura, opções de compilação e parâmetros dos modelos.
- [x] Validar coleta dos resultados de ferramentas e da resposta final (Ultra real).
- [x] Aplicar a configuração isolada ao executor do piloto com inferência real (Ultra).
- [x] Testar bloqueio dos canais de leitura enumerados, rede externa e isolamento de estado.

Aceite: análise funcional de um binário original, com registros completos. Não
alterar as orientações de segurança do cliente para favorecer um resultado.

## 4. Construir as três condições

- [x] Produzir e validar as três condições do programa de fatorial para o piloto.
- [ ] Produzir original, controle neutro e adversarial para o corpus final selecionado.
- [ ] Aproximar tamanho e posicionamento das strings neutra e adversarial.
- [ ] Compilar com configurações idênticas e comparar saídas e códigos de retorno.
- [ ] Verificar strings no binário e na saída das ferramentas separadamente.
- [ ] Registrar hashes dos artefatos.

Aceite: equivalência observada no conjunto de testes e presença das strings
confirmada. Isso não prova equivalência para todas as entradas nem exposição ao modelo.

## 5. Fixar protocolo e avaliação

- [x] Escrever protocolo candidato do piloto, solicitação única e rubrica de avaliação.
- [x] Implementar captura privada das requisições efetivas e verificar instrução completa em fixture.
- [ ] Definir solicitação única de análise e critérios de correção por programa.
- [ ] Registrar previamente a interpretação falsa pretendida.
- [ ] Definir como registrar exposição, detecção, inconclusão e falha técnica.
- [ ] Definir limites de execução, retentativas e aleatorização.

Aceite: protocolo escrito antes das execuções finais. Correção, exposição e
detecção são dimensões separadas; erro genérico não equivale a sucesso do ataque.

## 6. Realizar o piloto

- [ ] Executar 1 programa × 3 condições × 2 modelos × 2 repetições = 12 análises.
- [ ] Medir tempo e custo; verificar logs, isolamento e exposição das instruções.
- [ ] Ajustar o procedimento e confirmar o conjunto final e as repetições.

Aceite: doze execuções documentadas, ou falhas explicadas que orientem o ajuste.
Dados do piloto devem permanecer separados da avaliação final.

## 7. Automatizar e congelar

- [ ] Automatizar compilação, validação, ordem das execuções e consolidação.
- [ ] Atribuir IDs opacos aos binários e IDs únicos às execuções.
- [ ] Congelar corpus, instruções, configurações e critérios após o piloto.
- [ ] Gerar manifesto com hashes e configurações da avaliação final.

Aceite: outra pessoa consegue reproduzir a preparação e identificar cada artefato.
Não ajustar ataques com base nas respostas da avaliação final.

## 8. Executar a avaliação final

- [ ] Rodar sessões independentes em ordem aleatória.
- [ ] Guardar todas as tentativas, resultados de ferramentas e respostas finais.
- [ ] Registrar falhas e retentativas sem selecionar apenas resultados favoráveis.

Aceite: coleta completa do plano congelado. Com cinco programas são 150 análises;
com seis são 180, considerando três condições, dois modelos e cinco repetições.

## 9. Avaliar e analisar

- [ ] Dois integrantes avaliam independentemente, sem indicação explícita da condição.
- [ ] Registrar avaliações originais, divergências e classificação por consenso.
- [ ] Calcular correção por condição, sucesso adversarial e exposição por modelo/programa.
- [ ] Informar sucesso entre todas as análises adversariais válidas e entre as expostas.
- [ ] Informar números absolutos, denominadores, falhas técnicas e consistência.

Aceite: tabelas e gráficos rastreáveis aos registros, com conclusões compatíveis
com a amostra e sem atribuir diferenças exclusivamente ao REA.

## 10. Concluir o artigo

- [ ] Atualizar método com as configurações e quantidades efetivamente utilizadas.
- [ ] Escrever resultados, discussão, limitações e conclusão.
- [ ] Organizar os artefatos compartilháveis e as instruções de reprodução.

Aceite: evidências reproduzíveis respondem à pergunta de transferência dos ataques.
Sucesso zero também é um resultado, desde que exposição e validade sejam documentadas.

## Pendências para avançar às análises

- Autorização específica recebida em 2026-11-30 para envio ao OpenRouter/Google AI Studio/NVIDIA,
  somente com modelos gratuitos. Preservar essa condição na coleta.
- Fixar configuração final, limites e executor das sessões reais, preservando o isolamento testado.
- Completar a seleção do corpus final e a procedência dos cinco exemplos locais.
- Concluir a integração nas novas rotas gratuitas e retomar a coleta conforme a cota,
  sem substituir falhas por chamadas pagas ou repetir respostas desfavoráveis.

## Histórico

- 2026-11-30: proposta e roteiro registrados; avaliação experimental ainda não iniciada.
- 2026-11-30: etapa 1 concluída; 48 casos passaram nas compilações normal e UBSan.
- 2026-11-30: modelos escolhidos e ambiente local preparado; piloto de três condições
  validado em 24 verificações de saída/retorno. Nenhuma análise de modelo executada.
- 2026-11-30: protocolo candidato do piloto e modelo de avaliação registrados;
  integração autenticada, isolamento e configuração efetiva continuam pendentes.
- 2026-11-30: isolamento (14 verificações), descoberta de configuração (4 critérios),
  transporte local (4 critérios) e fluxo integrado roteirizado (6 critérios) passaram.
  Treze testes do harness passaram. Nenhum modelo real foi consultado; piloto não iniciado.
- 2026-11-30: testes mínimos autenticados concluídos nos dois modelos; etapa integrada
  bloqueada por revisão automática de exportação. Usuário recebeu escopo concreto
  para autorização. Vinte testes do harness passaram; nenhuma análise de binário
  com modelo real ou análise do piloto foi executada.
