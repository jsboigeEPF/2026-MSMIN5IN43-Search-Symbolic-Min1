import { TestBed } from '@angular/core/testing';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { App } from './app';

const home = { affirmations: [], etude: { actuel: [], historique: [] }, enLigne: false, proprietes: {} };

describe('App', () => {
  afterEach(() => vi.unstubAllGlobals());

  async function render(response: Response) {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(response));
    const fixture = TestBed.createComponent(App);
    await new Promise((resolve) => setTimeout(resolve));
    await fixture.whenStable();
    return fixture.nativeElement as HTMLElement;
  }

  it('signale le mode hors ligne', async () => {
    const page = await render(new Response(JSON.stringify(home)));
    expect(page.textContent).toContain('Mode hors ligne');
  });

  it('affiche une erreur si le serveur ne répond pas', async () => {
    const page = await render(new Response('', { status: 500 }));
    expect(page.querySelector('[role=alert]')?.textContent).toContain('500');
  });
});
