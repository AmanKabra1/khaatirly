import { useEffect, useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Banknote, CreditCard, QrCode, ReceiptText } from "lucide-react";
import QRCode from "qrcode";
import { call } from "../../shared/api/client";
import type { Bill, PayMethod } from "../../shared/api/types";
import { BillLines } from "../../shared/BillLines";
import { formatPaise } from "../../shared/money";
import { Button, Card, ErrorText } from "../../shared/ui";

const WAYS = [
  { method: "upi", label: "UPI", Icon: QrCode },
  { method: "cash", label: "Cash", Icon: Banknote },
  { method: "card", label: "Card", Icon: CreditCard },
] as const;

interface Props { token: string; bill: Bill | null; served: boolean }

export function BillCard({ token, bill, served }: Props) {
  const queries = useQueryClient();
  const send = useMutation({
    mutationFn: (method?: PayMethod) =>
      method
        ? call<Bill>("/guest/bill/pay", { method: "POST", token, body: { method } })
        : call<Bill>("/guest/bill", { method: "POST", token }),
    onSuccess: (data) => queries.setQueryData(["bill", token], data),
  });

  if (!bill) {
    return (
      <Card className="mt-4">
        <p className="font-semibold">{served ? "Finished your meal?" : "Ready to pay?"}</p>
        <Button quiet={!served} disabled={send.isPending} onClick={() => send.mutate(undefined)}
          className="mt-2 flex w-full items-center justify-center gap-2">
          <ReceiptText aria-hidden className="size-4" />Get the bill
        </Button>
        <ErrorText error={send.error} />
      </Card>
    );
  }
  return (
    <Card className="mt-4">
      <BillLines bill={bill} />
      <p className="mt-4 font-semibold">How will you pay?</p>
      <div className="mt-2 grid grid-cols-3 gap-2">
        {WAYS.map(({ method, label, Icon }) => (
          <Button key={method} quiet={bill.method !== method} aria-pressed={bill.method === method}
            disabled={send.isPending} onClick={() => send.mutate(method)}
            className="flex items-center justify-center gap-2">
            <Icon aria-hidden className="size-4" />{label}
          </Button>
        ))}
      </div>
      {bill.method === "upi" && (bill.upi_link
        ? <UpiCode link={bill.upi_link} total={bill.total_paise} />
        : <p className="mt-3 text-sm">Ask your waiter for the restaurant's UPI code.</p>)}
      {bill.method && (
        <p role="status" className="mt-3 rounded-lg bg-amber-100 p-3 text-sm font-medium">
          {bill.method === "upi"
            ? "After paying, show your waiter the success screen. They will close the bill."
            : `Your waiter is coming to collect ${formatPaise(bill.total_paise)} by ${bill.method}.`}
        </p>
      )}
      <ErrorText error={send.error} />
    </Card>
  );
}

function UpiCode({ link, total }: { link: string; total: number }) {
  const [image, setImage] = useState("");
  useEffect(() => {
    void QRCode.toDataURL(link, { width: 400, margin: 1 }).then(setImage);
  }, [link]);
  return (
    <div className="mt-3 grid justify-items-center gap-2">
      <a href={link} className="grid min-h-11 w-full place-items-center rounded-xl bg-orange-900 font-semibold text-white">
        Pay {formatPaise(total)} in a UPI app
      </a>
      {image && <img src={image} alt="UPI QR code for this bill" className="w-48" />}
      <p className="text-xs">Or scan this from another phone.</p>
    </div>
  );
}

export function PaidScreen({ bill, onDone }: { bill: Bill; onDone: () => void }) {
  return (
    <main className="mx-auto max-w-md p-4">
      <h1 className="awning -mx-4 -mt-4 mb-6 px-5 py-6 text-center text-3xl font-semibold">Thank you!</h1>
      <p role="status" className="text-center">Your payment is received. Come again soon.</p>
      <Card className="mt-4"><BillLines bill={bill} /></Card>
      <div className="mt-4 grid gap-2 print:hidden">
        <Button onClick={() => window.print()}>Print or save the bill</Button>
        <Button quiet onClick={onDone}>Close</Button>
      </div>
    </main>
  );
}
