import type { QueryClient } from "@tanstack/react-query";

/**
 * O resumo de um lote (quantos lançamentos, créditos, débitos e saldo) e o próximo número livre do mês mudam quando um lote é criado ou um lançamento entra, é editado,
 * apagado ou estornado. A chave de cada consulta de lote começa pelo caminho da API (a lista, o lote aberto, o próximo número), então se invalidam todas por esse começo.
 */
export const invalidateEntryBatches = (queryClient: QueryClient) =>
  queryClient.invalidateQueries({
    predicate: ({ queryKey }) => typeof queryKey[0] === "string" && queryKey[0].startsWith("/api/entry-batches/"),
  });
