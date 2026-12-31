import { useState, useSyncExternalStore } from "react";
import { Smartphone } from "lucide-react";
import { Button, Card } from "../ui";
import { installed, installOffer, isIos, onOfferChange } from "./install";

const KEY = "khaatirly.install.later";
const QUIET_DAYS = 14;

const askedRecently = () => Date.now() - Number(localStorage.getItem(KEY) ?? 0) < QUIET_DAYS * 86_400_000;

/** Suggests adding the app to the home screen. "Not now" keeps it away for two weeks. */
export function InstallCard({ why }: { why: string }) {
  const offer = useSyncExternalStore(onOfferChange, installOffer);
  const [hidden, setHidden] = useState(() => installed() || askedRecently());
  if (hidden || (!offer && !isIos())) return null;

  const later = () => {
    localStorage.setItem(KEY, String(Date.now()));
    setHidden(true);
  };
  const add = async () => {
    await offer!.prompt();
    if ((await offer!.userChoice).outcome === "accepted") setHidden(true);
    else later();
  };

  return (
    <Card className="mt-3 mb-3 print:hidden">
      <p className="flex items-center gap-2 font-semibold">
        <Smartphone aria-hidden className="size-5 shrink-0 text-orange-900" />Add Khaatirly to your home screen
      </p>
      <p className="text-sm">{why}</p>
      {!offer && <p className="text-sm font-medium">Tap the Share button, then "Add to Home Screen".</p>}
      <div className="mt-2 flex gap-2">
        {offer && <Button onClick={() => void add()}>Install</Button>}
        <Button quiet onClick={later}>Not now</Button>
      </div>
    </Card>
  );
}
