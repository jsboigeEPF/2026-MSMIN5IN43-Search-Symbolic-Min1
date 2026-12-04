export type Verdict = 'confirme' | 'infirme' | 'nuance' | 'inverifiable' | 'non_verifie';

export const LABELS: Record<Verdict, string> = {
  confirme: 'Confirmé',
  infirme: 'Infirmé',
  nuance: 'À nuancer',
  inverifiable: 'Invérifiable',
  non_verifie: 'Pas encore vérifié',
};

export interface Result {
  verdict: Verdict;
  valeur: string | null;
  incertitudes: string[];
  requete: string | null;
  consulte_le: string | null;
}

export interface Claim extends Result {
  id: string;
  texte: string;
  origine: string;
  source?: string;
  url?: string;
  date_source?: string;
  citation?: string;
  recoupement?: { texte: string; url: string };
}

export interface Study {
  actuel: { fleuve: string; km: number; prefere: boolean }[];
  historique: { date: string; fleuve: string; km: number; revid: number }[];
}

export interface Home {
  affirmations: Claim[];
  etude: Study;
  enLigne: boolean;
  proprietes: Record<string, string>;
}

export interface Candidate {
  id: string;
  libelle: string;
  description: string;
}

export interface Understanding {
  sujet: string;
  propriete: string | null;
  valeur: number | null;
  annee: number | null;
  approximatif: boolean;
  candidats: Candidate[];
}

export async function call<T>(path: string, body?: unknown): Promise<T> {
  const response = await fetch(path, body === undefined ? undefined : {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  const data = await response.json().catch(() => null);
  if (!response.ok || data === null) {
    throw new Error(data?.erreur ?? `Le serveur local ne répond pas (${response.status}).`);
  }
  return data as T;
}
