import { Component, computed, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { call, Home, LABELS, Result, Understanding, Verdict } from './api';
import { ResultCard } from './result-card';

@Component({
  selector: 'app-root',
  imports: [FormsModule, ResultCard],
  templateUrl: './app.html',
})
export class App {
  protected readonly labels = LABELS;
  protected readonly home = signal<Home | null>(null);
  protected readonly understanding = signal<Understanding | null>(null);
  protected readonly result = signal<Result | null>(null);
  protected readonly busy = signal(false);
  protected readonly error = signal('');
  protected readonly filter = signal<Verdict | ''>('');

  protected readonly verdicts = computed(() => [
    ...new Set(this.home()?.affirmations.map((c) => c.verdict)),
  ]);
  protected readonly claims = computed(() =>
    (this.home()?.affirmations ?? []).filter((c) => !this.filter() || c.verdict === this.filter()),
  );
  protected readonly properties = computed(() => Object.entries(this.home()?.proprietes ?? {}));

  protected sentence = '';
  protected form = {
    entite: '',
    propriete: '',
    valeur: null as number | null,
    annee: null as number | null,
    approximatif: false,
  };

  constructor() {
    void this.run(async () => this.home.set(await call<Home>('/api/affirmations')));
  }

  protected analyse(): Promise<void> {
    this.reset();
    return this.run(async () => {
      const found = await call<Understanding>('/api/comprendre', { phrase: this.sentence });
      this.form = {
        entite: found.candidats[0]?.id ?? '',
        propriete: found.propriete ?? '',
        valeur: found.valeur,
        annee: found.annee,
        approximatif: found.approximatif,
      };
      this.understanding.set(found);
    });
  }

  protected verify(): Promise<void> {
    this.result.set(null);
    const label = this.understanding()?.candidats.find((c) => c.id === this.form.entite)?.libelle;
    return this.run(async () =>
      this.result.set(await call<Result>('/api/verifier', { ...this.form, libelle: label })),
    );
  }

  /** Une phrase modifiée invalide ce qui avait été compris et vérifié. */
  protected reset(): void {
    this.understanding.set(null);
    this.result.set(null);
    this.error.set('');
  }

  private async run(task: () => Promise<unknown>): Promise<void> {
    this.busy.set(true);
    this.error.set('');
    try {
      await task();
    } catch (error) {
      this.error.set(error instanceof Error ? error.message : String(error));
    } finally {
      this.busy.set(false);
    }
  }
}
