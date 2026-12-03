import { useState } from "react";

import { SCOPE_SELECT_MAX_RESULTS } from "@/components/filters/ScopeSelect";
import { useDebouncedValue } from "@/hooks/use-debounced-value";
import { useCondominiumsList, useCondominiumsRetrieve } from "@/lib/api/generated";
import { formatCode } from "@/lib/format/format";

/**
 * As opções de um campo de condomínio com busca no servidor: digitando o nome ou o número (o código), a API devolve poucos e o campo mostra
 * `0007 · Nome`; o condomínio já escolhido entra sempre, para o campo continuar mostrando o nome dele. Nada de ler os 100 primeiros e filtrar aqui.
 */
export function useCondominiumOptions(selectedId: string) {
  const [search, setSearch] = useState("");
  const term = useDebouncedValue(search.trim());
  const { data: found } = useCondominiumsList({ ...(term ? { query: term } : {}), limit: SCOPE_SELECT_MAX_RESULTS });
  const { data: selected } = useCondominiumsRetrieve(selectedId, { query: { enabled: selectedId !== "" } });

  const rows = [...(found?.results ?? [])];
  if (selected && !rows.some((row) => row.id === selected.id)) rows.unshift(selected);

  return {
    options: rows.map((row) => ({ value: row.id, label: `${formatCode(row.code)} · ${row.name}` })),
    onSearch: setSearch,
  };
}
