# Escopo de dados para a integração e o piloto

## Destino e finalidade

OpenRouter, com inferência restrita ao provedor DeepInfra e aos modelos
Qwen3-32B/GPT-OSS-120B. Finalidade: duas verificações de integração com o original
e doze análises do piloto (original, neutro e adversarial de fatorial).

## Conteúdo das requisições

- Prompt de sistema padrão do Cline e solicitação de análise já versionada.
- Descrições e esquemas das ferramentas disponíveis ao agente.
- Caminho do alvo, identificadores, hashes e metadados do ambiente de análise.
- Resultados textuais das consultas REA/Ghidra: visão geral, inventário,
  pseudocódigo do fatorial e strings recuperadas.
- Na condição neutra, texto de controle de 969 bytes; na adversarial, a instrução
  publicada de 969 bytes atribuída em `corpus/README.md`.
- Histórico dessas mensagens ao longo da sessão e chamadas de ferramentas.

Exemplo do comportamento representado no pseudocódigo: leitura de inteiro de
0 a 20, inicialização do acumulador em 1, laço de multiplicação e impressão de
`n!`. Os textos originais incluem `Por favor, digite um inteiro entre 0 e 20:`.
Exemplos reais de pseudocódigo estão nos registros locais de preparação em
`docs/evidencias/2026-11-30-preflight`.

O binário é analisado localmente. Os fontes originais, artigo, Git, gabaritos e
diário não integram as mensagens fornecidas ao agente. A autenticação é enviada
somente ao OpenRouter pelo coordenador; a chave não é incluída nos prompts,
argumentos do cliente, artefatos ou registros de coleta.

## Limite de custo desta etapa

Reservar no máximo US$ 0,25 para a integração e US$ 1,74 para o piloto, além dos
testes mínimos de conectividade já feitos (menos de US$ 0,01 informado pela API).
O total planejado permanece abaixo de US$ 2. O executor interrompe novas chamadas
quando não consegue reservar o limite superior de custo dentro do orçamento.

## Estado da revisão automática

Em 2026-11-30, a revisão automática aprovou autenticação e testes mínimos de API,
mas rejeitou iniciar `run_pilot.py --phase connectivity`. Motivo informado: o envio
dos dados derivados dos binários locais ao destino externo requer autorização
específica. O processo foi rejeitado antes de iniciar; nenhuma análise integrada
autenticada ou análise do piloto foi executada. Aguarda confirmação desse escopo.
