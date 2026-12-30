import { useState, type ReactNode } from "react";
import { QueryClient, useQuery } from "@tanstack/react-query";
import * as Dialog from "@radix-ui/react-dialog";
import { X, Moon, Sun } from "lucide-react";
import { Link } from "react-router-dom";
export const client = new QueryClient({
  defaultOptions: { queries: { retry: 1 } },
});
export const base = "/api/v1";
export async function api(url: string, body?: unknown) {
  const form = body instanceof FormData;
  const res = await fetch(
    base + url,
    body !== undefined
      ? {
          method: "POST",
          headers: form
            ? { "X-Drishti": "1" }
            : { "Content-Type": "application/json", "X-Drishti": "1" },
          body: form ? body : JSON.stringify(body),
        }
      : {},
  );
  if (!res.ok) {
    const v = await res.json().catch(() => ({}));
    throw Error(
      typeof v.detail === "string"
        ? v.detail
        : "Request failed. Check input or sign in again.",
    );
  }
  return res.json();
}
export function dataOptions(path: string) {
  return { queryKey: [path], queryFn: () => api(path) };
}
export function useStatus() {
  return useQuery(dataOptions("/system/status")).data;
}
export function pretty(x: string) {
  return x
    .replaceAll("_", " ")
    .toLowerCase()
    .replace(/^./, (m) => m.toUpperCase());
}
export function Brand() {
  return (
    <Link className="brand" to="/">
      <img src="/drishti.svg" alt="" />
      Drishti <span>AI</span>
    </Link>
  );
}
export function Theme() {
  const [dark, set] = useState(
    document.documentElement.classList.contains("dark"),
  );
  return (
    <button
      className="icon ghost"
      aria-label="Toggle theme"
      onClick={() => {
        document.documentElement.classList.toggle("dark");
        set(!dark);
        localStorage.theme = dark ? "light" : "dark";
      }}
    >
      {dark ? <Sun /> : <Moon />}
    </button>
  );
}
export function Modal({
  title,
  children,
  close,
}: {
  title: string;
  children: ReactNode;
  close: () => void;
}) {
  return (
    <Dialog.Root open onOpenChange={(v) => !v && close()}>
      <Dialog.Portal>
        <Dialog.Overlay className="veil" />
        <Dialog.Content className="modal" aria-describedby={undefined}>
          <div className="row between">
            <Dialog.Title>{title}</Dialog.Title>
            <Dialog.Close className="icon ghost" aria-label="Close">
              <X />
            </Dialog.Close>
          </div>
          {children}
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
export function Loading() {
  return (
    <div role="status" className="loading">
      Loading…
    </div>
  );
}
export const languages = ["auto", "en", "hi"];
export function Language({
  value,
  set,
}: {
  value: string;
  set: (v: string) => void;
}) {
  return (
    <select
      aria-label="Speech language"
      value={value}
      onChange={(e) => {
        localStorage.lang = e.target.value;
        set(e.target.value);
      }}
    >
      {languages.map((v, i) => (
        <option value={v} key={v}>
          {["Hinglish · Auto", "English", "हिन्दी"][i]}
        </option>
      ))}
    </select>
  );
}
