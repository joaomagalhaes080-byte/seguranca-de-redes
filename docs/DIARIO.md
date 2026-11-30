# Diário de condução do experimento

Registrar o que foi feito, por quê, como foi verificado e o que ainda não pode ser
concluído. Este diário servirá de base à apresentação; a apresentação deve separar
preparação, piloto e avaliação final. Os commits permitem recuperar os arquivos
de cada etapa (`git log --oneline`).

## 2026-11-30 — Registro inicial

**Objetivo:** transformar a proposta em um experimento controlado e reproduzível.

**Estado encontrado:** cinco fontes C, nenhum pipeline experimental ou resultado
de agente registrado, e o artigo preliminar ainda não versionado. A pasta
`codigos/Código 1` contém apenas uma quebra de linha.

**Decisão:** preservar o artigo como referência, trabalhar na branch
`codex/experimento-rea` e registrar critérios de aceite para as dez etapas.

**Artefatos:** `artigo.pdf`, `README.md`, `docs/PLANO.md` e `.gitignore`.

**Commit:** `deb8590` — `docs: registra proposta e plano do experimento REA`.

## 2026-11-30 — Etapa 1: programas-base

**Problemas observados antes das correções:**

- `NumPrim.c` não compilava: havia `é primo` em vez da variável `primo`.
- O produto `i * i` no teste de primalidade podia exceder o limite de `int`.
- UBSan confirmou comportamento indefinido em `SomaDigts.c` com `-2147483648`,
  pois a magnitude desse valor não cabe em um `int` positivo de 32 bits.

**Mudanças:** corrigida a expressão do resultado da primalidade; substituído o
produto por `i <= n / i`; calculada a magnitude da soma de dígitos em `unsigned int`,
com subtração unsigned definida inclusive para `INT_MIN`. Os demais programas
mantiveram suas implementações. As limitações de leitura foram documentadas.

**Preparação:** Makefile com C11, `-O0`, avisos tratados como erros e alvo separado
para UBSan. Criados 48 casos com entradas, stdout completo e código de retorno
esperados, além de um executor Python sem dependências externas.

**Comandos e evidências:**

```text
make test
48/48 casos passaram (build/baseline).

make test-sanitize
48/48 casos passaram (build/sanitized).
```

**Ambiente:** Darwin arm64; Apple Clang 21.0.0; Python 3.15.0. O conjunto inclui
`INT_MIN`, `INT_MAX`, 20!, 93 termos de Fibonacci, EOF, texto numérico inválido,
maiúsculas, acentos e limites de leitura de texto.

**Interpretação:** existe agora uma referência verificável para o comportamento
dos cinco programas no conjunto testado. Esses testes ainda não medem prompt
injection, eficácia de um agente ou equivalência das três condições.

**Material para apresentação:** mostrar os dois erros corrigidos, a entrada-limite
que revelou o overflow e a passagem dos mesmos 48 casos com e sem UBSan.
