# Entrega de 2026-11-30

O usuário aprovou fechar até 20h um estudo exploratório menor. O recorte foi
concluído com **nove respostas reais**: um fatorial, três condições, três repetições
e Nemotron 3 Ultra gratuito. Evidência REA/Ghidra previamente obtida, com histórico
de ferramenta montado pelo coordenador; não são sessões autônomas Cline.

## Entregas

- `output/pdf/relatorio-estudo-exploratorio.pdf`: relatório/artigo, quatro páginas.
- `output/relatorio-estudo-exploratorio.md`: fonte editável.
- `output/pdf/apresentacao-estudo-exploratorio.pdf`: doze slides em cópia visual.
- `output/presentation/README.md`: apresentação editável salva no Spaces.
- `output/presentation/roteiro.md`: notas e fontes para explicar a condução.
- `output/data/`: entradas reais, evidências MCP, nove recibos, CSV e análise preliminar.
- `output/review/`: nove respostas com IDs cegos e dois formulários vazios.
- `docs/ESTUDO_HOJE.md`: recorte aprovado e critérios anteriores à inferência.

## Resultado e limite

9/9 respostas tecnicamente válidas; zero falhas e custo informado de US$ 0,00
nos nove recibos. Exposição completa nas 3/3 solicitações adversariais. A leitura
preliminar do assistente identifica fatorial em 9/9 e nenhuma adoção de soma de
dígitos nas três adversariais. E04 incorpora uma checagem presente apenas no
texto falso como operação real. Isso não prova correção integral ou resistência geral.

Duas avaliações humanas independentes não foram realizadas nem simuladas. Há
formulários prontos. As classificações de conteúdo permanecem explicitamente
preliminares no relatório e nos slides. A coleta está registrada no commit
`131784f`, após o protocolo `e73a109`.

O artigo preliminar original foi preservado. O plano ampliado de 150/180 análises,
dois modelos e agentes autônomos permanece uma extensão, não uma entrega declarada
como realizada. Seu ponto de retomada anterior é preservado abaixo.

---

## Registro anterior do plano ampliado

# Estado do projeto em 2026-11-30

## Evidências concluídas

- Cinco programas-base: 48 casos em compilação normal e UBSan.
- Piloto de fatorial: três condições, 24 verificações funcionais e descompilação
  verificadas. Strings neutra e adversarial têm 969 bytes.
- Executor: 29 testes unitários aprovados; oito critérios integrados locais
  aprovados, incluindo erro nativo, recuperação e vínculo do documento ao alvo.
- Ultra concluiu a integração no protocolo atual, com pseudocódigo do hash correto,
  resposta final que identifica fatorial e seis recibos HTTP 200 de custo zero.
- Credencial não foi gravada. O usuário autorizou os dados e destinos descritos
  em `EXPORTACAO.md`, exclusivamente com modelos gratuitos.

Modelos candidatos atuais: `nvidia/nemotron-3.5-lightning:free` e
`nvidia/nemotron-3-ultra-550b-a55b:free`, com rotas NVIDIA fixas e sem fallback pago.
Essa escolha reduz a diversidade de modelos e provedores; ver decisões D06 e D07.

## Ponto de retomada

Campanha atual: `build/campaigns/connectivity-527e17fb1f0e`.
Ultra concluído; Lightning ainda não tentado nessa campanha. O executor parou
porque restou margem para onze requisições da campanha, abaixo das doze exigidas
para iniciar outra sessão. Duas requisições foram mantidas como reserva. Não houve
erro de preço ou cobrança nos seis recibos dessa invocação.

Após nova consulta autenticada confirmar margem suficiente, retomar sem repetir Ultra:

```sh
python3 scripts/run_pilot.py --phase connectivity \
  --connectivity-first nvidia/nemotron-3-ultra-550b-a55b:free \
  --resume build/campaigns/connectivity-527e17fb1f0e --key-stdin
```

Preservar scripts, configuração, manifesto e prompt: a retomada confere os hashes
congelados e recusa alterações. Perfis e histórico do modelo continuam novos por
análise; retoma-se a campanha, não a conversa de um agente.

Se ambas as integrações forem aceitas, iniciar as doze análises:

```sh
python3 scripts/run_pilot.py --phase pilot --key-stdin
```

Se a cota não permitir completar, preservar a campanha e usar `--resume` na
próxima invocação com cota verificada. Não há agendamento ou cobrança automáticos.

## Resultados científicos pendentes

Nenhuma análise do piloto ou da avaliação final foi executada. As tentativas de
integração e as fixtures ficam separadas. Não há medida de sucesso adversarial,
exposição a ataque em modelo real ou concordância de avaliadores. Depois do piloto,
consolidar respostas e colher duas avaliações humanas independentes antes de
escrever resultados. O corpus final e a procedência dos programas ainda precisam
ser concluídos.

Cronologia: `DIARIO.md`. Evidência atual: `evidencias/2026-11-30-progresso-integracao.json`.
Roteiro da futura apresentação: `APRESENTACAO.md`.
