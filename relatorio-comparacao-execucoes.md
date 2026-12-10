# Comparação: múltiplos agentes sequenciais vs. agente único

## Resumo

O agente único fez menos chamadas de ferramenta e precisou de menos retomadas
do Ralph. Porém, **nenhuma execução demonstrou que a API funciona**, pois ambas
terminaram sem executar os testes com sucesso.

A comparação não é um experimento controlado: o log do agente único já começa
carregando um plano e mostra a leitura de uma implementação e de testes existentes.
Portanto, não é possível atribuir a diferença de esforço apenas à estratégia de agentes.

## Números observados

| Indicador | Múltiplos agentes sequenciais | Agente único |
|---|---:|---:|
| Subagentes criados | 4 | 0 |
| Chamadas de ferramenta visíveis | 112 | 92 |
| Leituras de arquivos (`read`) | 31 | 37 |
| Listagens (`list`) | 13 | 14 |
| Escritas (`write`) | 18 | 17 |
| Atualizações do plano (`update_plan`) | 24 | 16 |
| Comandos de shell (`bash`) | 12 | 2 |
| Retomadas do Ralph | 2 | 1 |
| Testes executados com sucesso | Não demonstrado | Não demonstrado |

Contagem feita a partir das chamadas exibidas nos logs, incluindo planejamento,
execução principal e subagentes. Chamadas não equivalem a requisições ao modelo,
tempo ou custo. Os quatro subagentes reportam 64 chamadas de ferramenta no total.

## Múltiplos agentes sequenciais

- Os quatro subagentes fizeram, nesta ordem: inspeção de estrutura; inspeção de
  arquivos e dependências; implementação dos testes; revisão de documentação e
  dependências. As duas inspeções iniciais têm escopos sobrepostos.
- A implementação principal ficou com o agente coordenador. Não houve divisão
  paralela dos módulos da API no fluxo registrado.
- A afirmação final de que as tarefas foram executadas “em paralelo” contradiz
  o log: cada subagente termina antes do próximo começar.
- O próprio agente reconheceu que a dedução de estoque não estava protegida
  adequadamente contra disputas concorrentes. Mesmo assim, marcou essa tarefa
  como concluída; não há correção posterior demonstrada.
- Segundo a resposta do agente, os testes não rodaram por ausência de `pytest`.
  O Ralph inicialmente identificou essa pendência, mas depois aceitou a conclusão
  após novas marcações no plano, sem nova tentativa de teste registrada.

## Agente único

- Respeitou a instrução de não criar subagentes e trabalhou diretamente sobre
  arquivos existentes.
- Fez alterações na API, testes e documentação; na retomada, adicionou os
  inicializadores ausentes dos quatro módulos de rotas.
- Releu vários arquivos após o reinício de contexto, gerando trabalho repetido.
- Segundo a resposta do agente, a allow-list do shell impediu a execução de
  `pytest`. Não há resultado de testes confirmando o funcionamento.
- O Ralph também encerrou com base nas tarefas marcadas como concluídas,
  apesar da verificação pendente.

## Conclusão e recomendação

**Neste registro, o agente único teve menor overhead operacional, mas não
demonstrou qualidade superior nem permite concluir menor tempo ou custo.**
Faltam duração total, consumo acumulado de tokens e resultados de testes.

Para este caso, a delegação sequencial acrescentou inspeções sobrepostas sem
demonstrar benefício de paralelismo. A prioridade de melhoria é comum às duas
estratégias: não aceitar o plano marcado como concluído como prova de sucesso.
O encerramento deve exigir testes executados com sucesso e verificação do
requisito de estoque atômico, incluindo concorrência.

Para comparar as estratégias de forma justa, repetir com o mesmo estado inicial,
dependências e permissões de execução, registrando tempo, tokens e testes.

## Fontes e limites

- [Execução com múltiplos agentes](execution-multi-agent.txt)
- [Execução com agente único](execution-single-agent.txt)

Os logs mostram chamadas com argumentos truncados, mas não os resultados
completos das ferramentas nem o código final. As causas dos bloqueios dos testes
são relatos dos agentes, não diagnósticos independentes.
