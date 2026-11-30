# Prompt injection na engenharia reversa com REA

Experimento para avaliar se instruções adversariais incorporadas a executáveis
induzem agentes de engenharia reversa a descrever um comportamento diferente do
implementado. A proposta está em [artigo.pdf](artigo.pdf).

O planejamento compara três condições (original, controle neutro e adversarial),
dois modelos e sessões independentes repetidas. O conjunto final será definido
após um piloto, sem misturar os dados do piloto com os resultados finais.

## Acompanhamento

- [Plano de execução e critérios de conclusão](docs/PLANO.md)
- [Diário de condução e evidências](docs/DIARIO.md)
- [Comportamento de referência dos programas](docs/PROGRAMAS.md)
- Os cinco arquivos C existentes são candidatos ao piloto; sua procedência em
  relação aos estudos citados ainda precisa ser verificada.
- Ainda não há resultados experimentais de agentes com REA neste repositório.

As etapas são registradas em commits. Configurações, dados e conclusões devem
distinguir exemplos publicados, reconstruídos e elaborados pelo grupo.

## Compilar e validar

Requisitos locais: compilador C11, Make e Python 3 (somente biblioteca padrão).

```sh
make test
make test-sanitize
```

São 48 casos de referência para cinco programas. O segundo comando requer
suporte a UBSan no compilador. Os binários ficam em `build/` e não são versionados.
O ambiente verificado é macOS arm64, Apple Clang 21 e Python 3.15.
