import { useEffect, useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { call } from "../../shared/api/client";
import type { GameState } from "../../shared/api/types";
import { Button, ErrorText, Field } from "../../shared/ui";
import { useDialog } from "../../shared/ui/useDialog";

export function Game({ token, onClose }: { token: string; onClose: () => void }) {
  const panel = useDialog(onClose);
  const queries = useQueryClient();
  const key = ["game", token];
  const game = useQuery({
    queryKey: key,
    queryFn: () => call<GameState>("/guest/game", { token }),
    refetchInterval: 2_000,
  });
  const send = useMutation({
    mutationFn: ({ path, body }: { path: string; body: unknown }) =>
      call<GameState>(path, { method: "POST", token, body }),
    onSuccess: (data) => queries.setQueryData(key, data),
  });
  const [pick, setPick] = useState("");
  const state = game.data;
  useEffect(() => setPick(""), [state?.round_id]);

  const join = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const nickname = String(new FormData(event.currentTarget).get("nickname"));
    send.mutate({ path: "/guest/game/join", body: { nickname } });
  };

  return (
    <div ref={panel} role="dialog" aria-modal="true" aria-label="Guess the Dish"
      className="fixed inset-0 z-30 overflow-y-auto bg-orange-50 p-4">
      <div className="mx-auto max-w-md">
        <div className="flex items-center justify-between gap-3">
          <h2 className="text-2xl font-bold">Guess the Dish</h2>
          <Button quiet onClick={onClose}>Back to menu</Button>
        </div>
        <ErrorText error={game.error ?? send.error} />

        {state && !state.joined && (
          <form onSubmit={join} className="mt-4 grid gap-3">
            <p className="text-sm">
              Every table gets the same clues about one dish on the menu. Guess early for more
              points. One guess each round.
            </p>
            <Field label="Your table's game name" name="nickname" required maxLength={16} />
            <Button disabled={send.isPending}>Join the game</Button>
          </form>
        )}

        {state?.joined && (
          <>
            <p className="mt-3 text-sm font-semibold" role="status">
              {state.answer ? `Next round in ${state.seconds_left}s` : `${state.seconds_left}s to guess`}
            </p>
            <ol className="mt-2 grid gap-2">
              {state.clues.map((clue) => (
                <li key={clue} className="rounded-xl border border-orange-900/15 bg-white p-3 font-medium">{clue}</li>
              ))}
            </ol>
            {state.answer ? (
              <p role="status" className="mt-3 rounded-xl bg-amber-100 p-4 text-center">
                It was <strong>{state.answer}</strong>.{" "}
                {state.points_won ? `You won ${state.points_won}!` : "No points this time."}
              </p>
            ) : state.guessed ? (
              <p role="status" className="mt-3 text-center">Guess locked. Wait for the answer…</p>
            ) : (
              <div className="mt-3 flex gap-2">
                <select aria-label="Your guess" value={pick} onChange={(e) => setPick(e.target.value)}
                  className="min-h-11 min-w-0 flex-1 rounded-lg border border-orange-900/30 bg-white px-3">
                  <option value="">Pick a dish</option>
                  {state.choices.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
                </select>
                <Button disabled={!pick || send.isPending}
                  onClick={() => send.mutate({ path: "/guest/game/guess", body: { round_id: state.round_id, item_id: pick } })}>
                  Guess
                </Button>
              </div>
            )}
            <h3 className="mt-6 font-bold">Scores</h3>
            <ol className="mt-1 divide-y divide-orange-900/10">
              {state.scores.map((s, i) => (
                <li key={i} className={`flex justify-between gap-3 py-2 ${s.you ? "font-bold" : ""}`}>
                  <span className="min-w-0 wrap-anywhere">{i + 1}. {s.nickname}{s.you && " (you)"}</span>
                  <span className="tabular-nums">{s.points}</span>
                </li>
              ))}
            </ol>
            {state.scores.length < 2 && <p className="text-sm">You are the first table. Others can join any time.</p>}
          </>
        )}
      </div>
    </div>
  );
}
