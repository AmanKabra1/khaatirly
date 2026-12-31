import { useEffect, useState } from "react";
import { Gamepad2, Soup } from "lucide-react";
import { Button, Card } from "../../shared/ui";
import { Game } from "./Game";
import { QUOTES } from "./quotes";

/** A food line that changes while the kitchen works, and the way into the game. */
export function WhileYouWait({ token, waiting }: { token: string; waiting: boolean }) {
  const [at, setAt] = useState(() => Math.floor(Math.random() * QUOTES.length));
  const [playing, setPlaying] = useState(false);
  useEffect(() => {
    if (!waiting) return;
    const timer = window.setInterval(() => setAt((n) => (n + 1) % QUOTES.length), 8000);
    return () => window.clearInterval(timer);
  }, [waiting]);

  return (
    <Card className="mt-4 bg-gradient-to-br from-amber-50 to-orange-100">
      <p className="flex items-start gap-3">
        <Soup aria-hidden className="mt-1 size-6 shrink-0 text-orange-900 motion-safe:animate-bounce" />
        <span className="min-h-14 font-display text-lg leading-snug">
          {waiting ? QUOTES[at] : "Hope you enjoyed it. Stay for a round?"}
        </span>
      </p>
      <Button className="mt-2 flex w-full items-center justify-center gap-2" onClick={() => setPlaying(true)}>
        <Gamepad2 aria-hidden className="size-4" />Play with other tables
      </Button>
      {playing && <Game token={token} onClose={() => setPlaying(false)} />}
    </Card>
  );
}
