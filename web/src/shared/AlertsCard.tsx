import { useEffect, useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { Bell, Volume2 } from "lucide-react";
import { ALERTS, ring, type AlertKind } from "./alert";
import { staffCall } from "./api/client";
import { pushOn, pushSupported, turnPushOn } from "./push";
import { Button, ErrorText } from "./ui";

const FOR_ROLE: Record<string, AlertKind[]> = {
  owner: ["approval", "call", "money", "ready"],
  kitchen: ["order"],
  waiter: ["ready", "call", "money"],
};

/** Each person's own sounds, and the switch for notifications on a locked phone. */
export function AlertsCard({ role }: { role: string }) {
  const [on, setOn] = useState(false);
  useEffect(() => void pushOn().then(setOn), []);
  const enable = useMutation({ mutationFn: turnPushOn, onSuccess: () => setOn(true) });
  const test = useMutation({ mutationFn: () => staffCall("/push/test", { method: "POST" }) });
  return (
    <details className="mb-4 rounded-xl border border-orange-900/20 bg-white px-3 print:hidden">
      <summary className="flex min-h-11 cursor-pointer items-center gap-2 font-semibold">
        <Bell aria-hidden className="size-4" />
        Alerts and sounds: phone notifications {on ? "on" : "off"}
      </summary>
      <div className="grid gap-3 pb-3">
        <div className="flex flex-wrap gap-2">
          {FOR_ROLE[role]?.map((kind) => (
            <Button key={kind} quiet className="flex items-center gap-2" onClick={() => ring(kind)}>
              <Volume2 aria-hidden className="size-4" />{ALERTS[kind].label}
            </Button>
          ))}
        </div>
        <p className="text-sm">Tap a button to hear that sound.</p>
        {!pushSupported() ? (
          <p className="text-sm">This browser cannot show notifications. On an iPhone, add the app to the home screen first.</p>
        ) : on ? (
          <div className="flex flex-wrap items-center gap-2">
            <Button quiet disabled={test.isPending} onClick={() => test.mutate()}>Send a test notification</Button>
            <span className="text-sm">Lock the phone to try it.</span>
          </div>
        ) : (
          <Button disabled={enable.isPending} onClick={() => enable.mutate()}>Turn on phone notifications</Button>
        )}
        <ErrorText error={enable.error ?? test.error} />
      </div>
    </details>
  );
}
