import { useQuery } from "@tanstack/react-query";
import { staffCall } from "../../shared/api/client";
import type { Bill, ServiceRequest } from "../../shared/api/types";

export const useCalls = () =>
  useQuery({ queryKey: ["calls"], queryFn: () => staffCall<ServiceRequest[]>("/floor/requests"), refetchInterval: 10_000 });

/** Only the owner may ask for these. */
export const useBills = () =>
  useQuery({ queryKey: ["bills"], queryFn: () => staffCall<Bill[]>("/floor/bills"), refetchInterval: 5_000 });
