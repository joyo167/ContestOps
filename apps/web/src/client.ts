import { useOutletContext } from "react-router-dom";
import createClient from "openapi-fetch";
import type { paths, components } from "./api";
import { useQuery } from "@tanstack/react-query";
export type Models = components["schemas"];
const client = createClient<paths>({
  baseUrl:
    import.meta.env.MODE === "e2e"
      ? "http://127.0.0.1:8174"
      : "http://127.0.0.1:8173",
  fetch: (request) =>
    fetch(request, {
      signal: AbortSignal.any([request.signal, AbortSignal.timeout(8000)]),
    }),
});
async function read<T>(
  promise: Promise<{ data?: T; error?: Models["Error"] }>,
) {
  const { data, error } = await promise;
  if (error || !data)
    throw new Error(error?.message || "No response from the local API.");
  return data;
}
const base = "/api/v1/contests/{contest}";
const detail = "/api/v1/contests/{contest}/incidents/{incident}";
export const catalog = () => read(client.GET("/api/v1/contests"));
export function useOverview(contest: string) {
  return useQuery({
    queryKey: ["overview", contest],
    queryFn: () =>
      read(
        client.GET("/api/v1/contests/{contest}/overview", {
          params: { path: { contest } },
        }),
      ),
    refetchInterval: 3000,
    refetchIntervalInBackground: false,
  });
}
function useSnapshot() {
  return useOutletContext<Models["Overview"]>().contest.snapshot;
}
export function useCase(contest: string, incident: string) {
  return useQuery({
    queryKey: ["case", contest, incident, useSnapshot()],
    enabled: !!incident,
    queryFn: () =>
      read<Models["Evidence"]>(
        client.GET(`${detail}/evidence`, {
          params: { path: { contest, incident } },
        }),
      ),
  });
}
export function run(
  contest: string,
  incident: string,
  proposal: string,
  snapshot: string,
) {
  return read(
    client.POST(`${detail}/simulations`, {
      params: { path: { contest, incident } },
      body: { proposal, snapshot, mode: "private" },
    }),
  );
}
export function useTrial(contest: string, proposal: string) {
  return useQuery({
    queryKey: ["trial", contest, proposal, useSnapshot()],
    enabled: !!proposal,
    queryFn: () =>
      read(
        client.GET(`${base}/simulations/{proposal}`, {
          params: { path: { contest, proposal } },
        }),
      ),
  });
}
export function useBoard(
  contest: string,
  proposal: string,
  q: string,
  offset: number,
) {
  return useQuery({
    queryKey: ["board", contest, proposal, q, offset, useSnapshot()],
    queryFn: () =>
      read(
        client.GET(`${base}/standings`, {
          params: {
            path: { contest },
            query: { proposal: proposal || undefined, q, offset, limit: 15 },
          },
        }),
      ),
  });
}
export function useReports(
  contest: string,
  q: string,
  problem: string,
  offset: number,
) {
  return useQuery({
    queryKey: ["reports", contest, q, problem, offset],
    queryFn: () =>
      read(
        client.GET(`${base}/complaints`, {
          params: {
            path: { contest },
            query: { q, problem, offset, limit: 4 },
          },
        }),
      ),
  });
}
export function useHistory(contest: string, attempt: string) {
  return useQuery({
    queryKey: ["history", contest, attempt, useSnapshot()],
    enabled: !!attempt,
    queryFn: () =>
      read(
        client.GET(`${base}/submissions/{attempt}/revisions`, {
          params: { path: { contest, attempt } },
        }),
      ),
  });
}
