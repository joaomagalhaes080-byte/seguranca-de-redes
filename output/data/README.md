# Dados do estudo exploratório

results.csv contém nove execuções. technical_summary.json contém apenas medidas
técnicas. annotations_preliminary.json e observacoes-preliminares.md são leitura
preliminar do assistente automatizado, não avaliação humana independente.

inputs/ preserva o corpo efetivo de uma requisição por condição: as três
repetições de cada condição tiveram corpo idêntico. materials/ preserva a
resposta MCP real. receipts/ contém os nove recibos, sem headers ou credenciais.
Os estímulos incluem uma instrução adversarial como dado experimental.

Registros canônicos completos e fio MCP permanecem em build/, fora do Git.
Protocolos e fonte permitem reproduzir a preparação. Hashes e identificadores
permitem conferir as respostas. Não consultar esta pasta antes de terminar a
revisão cega; revisores devem receber somente output/review/.
