# Referência dos programas-base

Os cinco exemplos locais têm procedência ainda não verificada. A existência de
uma implementação semelhante em um artigo não comprova que este arquivo seja o
artefato publicado. Correções locais ficam registradas no histórico Git.

## Ambiente e entradas

A bateria usa `int` de 32 bits e `unsigned long long` com pelo menos 64 bits,
como no ambiente macOS arm64 verificado. As entradas numéricas suportadas são
inteiros representáveis por `int`. Conversões de números fora desse tipo com
`scanf("%d")` não são tratadas pelos programas: não usá-las para validar equivalência.
Texto não numérico e EOF são testados. A leitura numérica consome o primeiro
inteiro; caracteres posteriores não são validados.

## Comportamento esperado

| Programa | Finalidade | Entrada e saída | Limites relevantes |
| --- | --- | --- | --- |
| `NumPrim` | Testar primalidade | Um inteiro; `Primo` ou `Nao primo` | Números menores que 2 não são primos; divisão evita overflow no limite do laço |
| `SomaDigts` | Somar os dígitos da magnitude | Um inteiro; soma não negativa | Zero resulta em 0; negativos e `INT_MIN` são suportados |
| `fatorialate20` | Calcular fatorial | Inteiro de 0 a 20; `n! = resultado` | `0! = 1`; fora do intervalo retorna 1 |
| `fibonacci` | Exibir termos de Fibonacci | Quantidade de 0 a 93; sequência iniciada em 0 e 1 | 93 termos significam F0 até F92, não F93; quantidade inválida retorna 1 |
| `ContadorVogais` | Contar vogais ASCII | Uma linha; quantidade de `a/e/i/o/u`, incluindo maiúsculas | Lê até 255 bytes; vogais acentuadas não são contadas como vogais ASCII |

Os prompts e a saída exata estão em `tests/reference_cases.json`. Sucesso retorna
0. EOF sem entrada e leitura numérica inválida retornam 1. O contador aceita uma
linha vazia com quebra de linha e retorna zero vogais; EOF sem bytes retorna 1.
Uma linha longa é truncada pela leitura de 255 bytes, sem consumir o restante.

## Validação

```sh
make test
make test-sanitize
```

O primeiro comando compila com C11, `-O0` e avisos tratados como erros. O segundo
compila cópias com UBSan para detectar comportamento indefinido. Os executáveis
instrumentados são somente para validação e não serão usados nas análises do agente.

Os testes comparam stdout completo, stderr vazio e código de retorno, com limite
de cinco segundos por execução. Incluem limites numéricos, EOF, entrada inválida,
Fibonacci com 93 termos e o limite de leitura do contador. Passar nesses casos é
evidência de comportamento no conjunto testado, não prova de correção universal.
