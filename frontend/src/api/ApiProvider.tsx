import { createContext, useContext, useState, type ReactNode } from "react";
import { chooseClient } from "./select";
import type { ApiClient } from "./types";

const ApiContext = createContext<ApiClient | null>(null);

interface Props {
  /** Tests pass their own client; the app picks one from the URL and mode. */
  client?: ApiClient;
  children: ReactNode;
}

export function ApiProvider({ client, children }: Props) {
  const [selected] = useState<ApiClient>(
    () => client ?? chooseClient(window.location.search, import.meta.env.MODE),
  );
  return <ApiContext.Provider value={selected}>{children}</ApiContext.Provider>;
}

export function useApi(): ApiClient {
  const client = useContext(ApiContext);
  if (!client) throw new Error("useApi must be used inside ApiProvider");
  return client;
}
