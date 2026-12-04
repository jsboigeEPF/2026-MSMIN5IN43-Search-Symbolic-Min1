import { Component, input } from '@angular/core';
import { LABELS, Result } from './api';

@Component({
  selector: 'app-result-card',
  template: `
    @let r = result();
    <article [class]="r.verdict">
      <span class="badge">{{ labels[r.verdict] }}</span>
      <ng-content />
      @if (r.valeur !== null) {
        <p>Valeur trouvée : <strong>{{ r.valeur }}</strong></p>
      }
      @for (note of r.incertitudes; track $index) {
        <p class="muted">Incertitude : {{ note }}</p>
      }
      @if (r.consulte_le) {
        <p class="muted">Données consultées le {{ r.consulte_le }}</p>
      }
      @if (r.requete) {
        <details><summary>Requête SPARQL</summary><pre>{{ r.requete }}</pre></details>
      }
    </article>
  `,
})
export class ResultCard {
  readonly result = input.required<Result>();
  protected readonly labels = LABELS;
}
