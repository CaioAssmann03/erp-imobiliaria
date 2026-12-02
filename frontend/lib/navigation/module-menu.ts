/** Ícone de um item do menu; quem desenha (Rail, ModuleMenu) liga cada chave a um ícone. */
export type MenuIcon =
  | "building"
  | "door"
  | "users"
  | "layers"
  | "home"
  | "file"
  | "folder"
  | "percent"
  | "receipt"
  | "wallet"
  | "list"
  | "play"
  | "landmark"
  | "plus"
  | "calculator"
  | "trending-down"
  | "scale"
  | "banknote"
  | "shield";

export interface MenuItem {
  label: string;
  description: string;
  icon: MenuIcon;
  /** Sem `href` a tela ainda não existe: o item aparece desativado com "Em breve". */
  href?: string;
}

export interface MenuGroup {
  title: string;
  items: readonly MenuItem[];
}

export type ModuleKey = "home" | "condominiums" | "finance" | "current-account";

export interface AppModule {
  key: ModuleKey;
  label: string;
  icon: "dashboard" | "building" | "wallet" | "ledger" | "users";
  /**
   * Prefixos da URL que tornam o módulo o ativo. O módulo é do menu, não da pasta: o prefixo mais longo vence, então `/finance/statement`
   * é da Conta corrente e o resto de `/finance` é do Financeiro; Relatórios e Eventos moram no menu de um módulo com outro endereço.
   */
  prefixes: readonly string[];
  /** Link direto (sem menu) quando o módulo não tem grupos. */
  href?: string;
  groups: readonly MenuGroup[];
}

export const APP_MODULES: readonly AppModule[] = [
  { key: "home", label: "Painel", icon: "dashboard", prefixes: ["/dashboard"], href: "/dashboard", groups: [] },
  {
    key: "condominiums",
    label: "Condomínios",
    icon: "building",
    prefixes: ["/condominiums", "/reports"],
    groups: [
      {
        title: "Cadastros",
        items: [
          { label: "Condomínios", description: "Cadastro e ficha completa", icon: "building", href: "/condominiums" },
          { label: "Unidades", description: "Apartamentos, salas e garagens", icon: "door", href: "/condominiums/units" },
          { label: "Sub-contas", description: "Contas de cada condomínio", icon: "list", href: "/condominiums/cost-centers" },
          { label: "Pessoas", description: "Proprietários, inquilinos e síndicos", icon: "users", href: "/condominiums/persons" },
          { label: "Áreas", description: "Áreas comuns e reservas", icon: "home" },
        ],
      },
      {
        title: "Relatórios",
        items: [
          { label: "Ficha da unidade", description: "Tudo de uma unidade em uma página", icon: "file", href: "/reports/unit-sheet" },
          { label: "Relatórios", description: "Todos os relatórios do sistema", icon: "folder", href: "/reports" },
          { label: "Taxa de administração", description: "Cobrança por condomínio", icon: "percent", href: "/reports/administration-fee" },
          { label: "Inadimplência", description: "Boletos vencidos e não pagos", icon: "trending-down", href: "/reports/delinquency" },
          { label: "Prestação de contas", description: "Receitas e despesas do mês", icon: "wallet", href: "/reports/accountability" },
        ],
      },
    ],
  },
  {
    key: "finance",
    label: "Financeiro",
    icon: "wallet",
    prefixes: ["/finance", "/billing"],
    groups: [
      {
        title: "Contas a receber",
        items: [
          { label: "Inclusão de valores", description: "Taxas de cada unidade ou de todas", icon: "plus", href: "/billing/entries" },
          { label: "Cálculo da emissão", description: "Conferir cada boleto antes de emitir", icon: "calculator" },
          { label: "Emissão de boletos", description: "Emitir o mês e ver os problemas", icon: "play", href: "/billing/runs" },
          { label: "Boletos emitidos", description: "Boleto, e-mail enviado e pagamento", icon: "file", href: "/billing/documents" },
          { label: "Boleto extra", description: "Cobrança avulsa, fora da emissão do mês", icon: "receipt", href: "/billing/extra" },
        ],
      },
      {
        title: "Cobrança",
        items: [
          { label: "Inadimplência", description: "Boletos vencidos e não pagos", icon: "trending-down", href: "/reports/delinquency" },
          { label: "Acordos", description: "Parcelamento de dívidas", icon: "scale" },
        ],
      },
      {
        title: "Contas a pagar",
        items: [
          { label: "Contas a pagar", description: "Despesas a pagar e baixadas", icon: "banknote", href: "/finance/accounts-payable" },
          { label: "Guias fiscais", description: "Impostos e guias a recolher", icon: "file" },
        ],
      },
      {
        title: "Mais opções",
        items: [
          { label: "Sub-contas", description: "Contas de cada condomínio", icon: "list", href: "/condominiums/cost-centers" },
          { label: "Planos de cobrança", description: "Itens fixos de cada condomínio", icon: "folder", href: "/billing/plans" },
          { label: "Garantia de boletos", description: "Boletos garantidos e cedidos", icon: "shield" },
          { label: "Recibo", description: "Emissão de recibos", icon: "receipt" },
        ],
      },
    ],
  },
  {
    key: "current-account",
    label: "Conta corrente",
    icon: "ledger",
    prefixes: [
      "/finance/statement",
      "/finance/entries",
      "/finance/company-account",
      "/finance/cost-center-catalog",
      "/condominiums/events",
    ],
    groups: [
      {
        title: "Lançamentos",
        items: [
          { label: "Extrato", description: "Movimento de cada condomínio", icon: "file", href: "/finance/statement" },
          { label: "Lançamento manual", description: "Créditos e débitos avulsos", icon: "plus", href: "/finance/entries" },
          { label: "Conta da imobiliária", description: "Tarifas recebidas pela administradora", icon: "landmark", href: "/finance/company-account" },
        ],
      },
      {
        title: "Cadastros",
        items: [
          { label: "Catálogo de sub-contas", description: "Código e nome de cada sub-conta", icon: "folder", href: "/finance/cost-center-catalog" },
          { label: "Eventos", description: "Itens que entram no boleto", icon: "layers", href: "/condominiums/events" },
        ],
      },
    ],
  },
];

/** Todos os itens de todos os menus: um item compete pela URL aberta com os dos outros módulos (Eventos fica na Conta corrente, mas o endereço dele começa como o de Condomínios). */
export const MENU_ITEMS: readonly MenuItem[] = APP_MODULES.flatMap((appModule) => appModule.groups.flatMap((group) => group.items));

const isUnder = (pathname: string, prefix: string) => pathname === prefix || pathname.startsWith(`${prefix}/`);

/** Módulo da rota aberta (ou `null` na tela de login e em rotas desconhecidas): o dono do prefixo mais longo. */
export function activeModule(pathname: string | null): ModuleKey | null {
  if (!pathname) return null;
  const matches = APP_MODULES.flatMap((appModule) =>
    appModule.prefixes.filter((prefix) => isUnder(pathname, prefix)).map((prefix) => ({ key: appModule.key, length: prefix.length }))
  );
  return matches.sort((a, b) => b.length - a.length)[0]?.key ?? null;
}

/** Item ativo: a URL é a dele ou está dentro dela; o item mais específico entre `others` vence (Unidades dentro de /condominiums). */
export function isItemActive(item: MenuItem, others: readonly MenuItem[], pathname: string | null) {
  if (!item.href || !pathname) return false;
  const matches = (href: string) => pathname === href || pathname.startsWith(`${href}/`);
  if (!matches(item.href)) return false;
  const moreSpecific = others.some(
    (other) => other.href && other.href !== item.href && other.href.startsWith(`${item.href}/`) && matches(other.href)
  );
  return !moreSpecific;
}

/** Os grupos de um menu em até duas colunas, de cima para baixo: a primeira fica com a metade de cima (2 grupos: um em cada; 4 grupos: dois e dois). */
export function menuColumns(groups: readonly MenuGroup[]): readonly (readonly MenuGroup[])[] {
  const firstColumn = Math.ceil(groups.length / 2);
  return [groups.slice(0, firstColumn), groups.slice(firstColumn)].filter((column) => column.length > 0);
}
