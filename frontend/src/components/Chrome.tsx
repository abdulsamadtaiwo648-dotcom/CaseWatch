// Layout pieces from the design: the desktop sidebar, the header, the mobile bottom bar,
// the step bar and the footer. Classes are the design's own.
import type { ReactNode } from "react";
import Icon, { type IconName } from "./Icon";

export const AID_URL = "https://legalaidcouncil.gov.ng/";

export interface NavItem {
  title: string;
  icon: IconName;
  active: boolean;
  action: () => void;
}

const label = "text-sm font-bold tracking-[.095em] uppercase";

export function Sidebar({ nav, onBrand }: { nav: NavItem[]; onBrand: () => void }) {
  return (
    <aside className="sticky top-0 hidden h-screen flex-col bg-ink px-5 py-7 text-white lg:flex xl:px-6">
      <button onClick={onBrand} className="flex min-h-12 items-center gap-3 rounded-xl text-left" aria-label="CaseWatch, start a case">
        <span className="grid size-11 place-items-center rounded-xl bg-[#164a50] text-[#a8e4d9]"><Icon name="brand" size={25} /></span>
        <span><span className="block text-xl font-bold tracking-[-.035em]">CaseWatch</span><span className="block text-sm text-[#bfcbd8]">Detention clock</span></span>
      </button>
      <p className={`${label} mt-12 mb-3 px-3 text-[#a8b8c9]`}>Workspace</p>
      <nav aria-label="Workspace" className="space-y-1">
        {nav.map((item) => (
          <button key={item.title} onClick={item.action} aria-current={item.active ? "page" : undefined}
            className={`flex min-h-12 w-full items-center gap-3 rounded-xl px-3 text-left text-base font-medium ${item.active ? "bg-[#1f3947] text-[#c1f2e8]" : "text-[#dae3e9] hover:bg-[#203047]"}`}>
            <Icon name={item.icon} />{item.title}
          </button>
        ))}
      </nav>
      <div className="mt-auto border-t border-[#344256] pt-4">
        <a href={AID_URL} target="_blank" rel="noreferrer" className="flex min-h-12 items-center gap-3 rounded-xl px-3 text-base text-[#e0e8ef] hover:bg-[#203047]">
          <Icon name="aid" />Get free legal aid<Icon name="upRight" size={15} />
        </a>
      </div>
    </aside>
  );
}

export function Header({ current, onBrand, children }: { current: string; onBrand: () => void; children?: ReactNode }) {
  return (
    <header className="border-b border-line bg-white">
      <div className="mx-auto flex min-h-[64px] max-w-[1176px] items-center justify-between gap-4 px-4 sm:px-7 lg:min-h-[74px] xl:px-10">
        <button onClick={onBrand} className="flex min-h-12 items-center gap-2 rounded-xl text-lg font-bold tracking-[-.03em] lg:hidden">
          <span className="grid size-9 place-items-center rounded-[10px] bg-[#e3f1ed] text-teal"><Icon name="brand" size={22} /></span>CaseWatch
        </button>
        <div className="hidden items-center gap-2.5 text-base lg:flex">
          <span className="text-muted">Workspace</span><span aria-hidden="true" className="text-muted">/</span><span className="font-semibold">{current}</span>
        </div>
        {children ?? (
          <span className="inline-flex items-center gap-2 rounded-full border border-[#d9e6e1] bg-[#f0f7f4] px-3 py-1.5 text-sm font-semibold text-[#285e53]">
            <span className="size-1.5 rounded-full bg-teal" />Demo mode
          </span>
        )}
      </div>
    </header>
  );
}

export function BottomNav({ nav }: { nav: NavItem[] }) {
  return (
    <nav aria-label="Workspace" className="sticky bottom-0 z-10 grid grid-cols-3 border-t border-line bg-white px-2 pb-[env(safe-area-inset-bottom)] lg:hidden">
      {nav.map((item) => (
        <button key={item.title} onClick={item.action} aria-current={item.active ? "page" : undefined}
          className={`my-1 flex min-h-12 flex-col items-center justify-center gap-1 rounded-lg px-1 text-sm font-semibold ${item.active ? "bg-[#eaf4f0] text-[#096563]" : "text-muted hover:bg-paper"}`}>
          <Icon name={item.icon} size={18} />{item.title}
        </button>
      ))}
    </nav>
  );
}

export function StepBar({ step, names }: { step: number; names: readonly string[] }) {
  return (
    <div className="mb-4 flex items-center justify-between gap-3 lg:mb-5">
      <div className="flex flex-wrap items-center gap-x-2 text-sm">
        <span className="font-bold text-[#146766]">Step {step} of 4</span><span aria-hidden="true" className="text-muted">·</span>
        <span className="font-medium text-muted">{names[step - 1]}</span>
      </div>
      <div aria-hidden="true" className="flex w-20 shrink-0 gap-1 sm:w-[144px] sm:gap-1.5">
        {names.map((name, i) => <span key={name} className={`h-1.5 flex-1 rounded-full ${i < step ? "bg-teal" : "bg-[#dce5e3]"}`} />)}
      </div>
    </div>
  );
}

export function Footer() {
  return (
    <footer className="mt-3 flex flex-wrap items-center justify-between gap-x-3 border-t border-line px-1 pt-1.5 sm:mt-4 sm:px-0">
      <p className="flex min-h-11 items-center gap-2 text-sm text-muted"><Icon name="info" size={17} />This is guidance, not legal advice.</p>
      <a href={AID_URL} target="_blank" rel="noreferrer" className="inline-flex min-h-11 items-center gap-1.5 text-sm font-semibold text-[#096c6b] underline-offset-4 hover:underline">Get free legal aid <Icon name="upRight" size={15} /></a>
    </footer>
  );
}

export const LABEL_CLASS = label;
