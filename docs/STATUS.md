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
