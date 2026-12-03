import Link from "next/link";

import { AssistantChat } from "@/components/assistant/AssistantChat";
import { Brand } from "@/components/brand/Brand";
import { GlobalSearch } from "./search/GlobalSearch";
import { MobileMenu } from "./menu/MobileMenu";
import { Rail } from "./rail/Rail";

/**
 * Server Component sem dados nem cookies (o mesmo HTML para todos): monta o esqueleto. O tema vem de atributos do <html>
 * (ver `APPEARANCE_INIT_SCRIPT`).
 *
 * Desktop (lg+): a rail de ícones à esquerda (cada módulo abre seu cartão de menu) e, ao lado, a área de conteúdo com a busca no topo.
 * Celular: tela inteira. Barra fixa no topo (menu lateral, marca, busca); a navegação, as configurações e o sair ficam no menu lateral.
 * `data-app-shell` marca o shell para os estilos só do dashboard (ver `globals.css`). `group/shell` deixa o que está dentro do conteúdo reagir ao que flutua sobre ele
 * (a barra de `FormActions` deixa livre o canto do botão Ajuda, que ela reconhece por `data-assistant-trigger`).
 */
export function AppShell({ children }: { children: React.ReactNode }) {
  return (
    <div data-app-shell className="group/shell min-h-screen bg-canvas lg:flex">
      <Rail />

      <div className="flex min-h-screen min-w-0 flex-1 flex-col bg-shell">
        <header className="sticky top-0 z-30 flex h-14 items-center gap-2 bg-shell/90 px-4 backdrop-blur-md lite:bg-shell lg:h-16 lg:justify-center lg:px-8">
          <MobileMenu />
          <Link href="/dashboard" className="lg:hidden">
            <Brand />
          </Link>
          <div className="ml-auto flex items-center gap-0.5 lg:ml-0 lg:w-full lg:max-w-xl">
            <div className="lg:w-full">
              <GlobalSearch />
            </div>
          </div>
        </header>

        <main className="min-w-0 flex-1 px-4 pt-2 pb-8 lg:px-8 lg:pt-1">{children}</main>
      </div>

      <AssistantChat />
    </div>
  );
}
