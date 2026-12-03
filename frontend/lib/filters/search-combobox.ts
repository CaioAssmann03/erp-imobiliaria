const normalize = (text: string) => text.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().trim();
const digitsOf = (text: string) => text.replace(/\D/g, "");

/** A primeira opção que o texto digitado descreve (pelo nome ou, se há números, pelos dígitos do código ou do documento), ou nenhuma. */
export function firstMatch<T extends { label: string }>(options: readonly T[], text: string): T | undefined {
  const term = normalize(text);
  const digits = digitsOf(text);
  return options.find((option) => normalize(option.label).includes(term) || (digits !== "" && digitsOf(option.label).includes(digits)));
}

/**
 * Qual tecla completa o texto digitado num `SearchCombobox`: o Tab (sem Shift) e o Enter (sem Shift, Ctrl, Alt nem Meta, e fora de uma composição de
 * acento ou de IME, em que o Enter é de quem compõe). As outras teclas não completam nada.
 */
export function completionKey(event: Pick<KeyboardEvent, "key" | "shiftKey" | "ctrlKey" | "altKey" | "metaKey" | "isComposing">): "tab" | "enter" | null {
  if (event.key === "Tab") return event.shiftKey ? null : "tab";
  if (event.key === "Enter" && !event.shiftKey && !event.ctrlKey && !event.altKey && !event.metaKey && !event.isComposing) return "enter";
  return null;
}
