<script>
  import { onMount } from 'svelte';

  let generating = false;
  let content = '';
  let error = null;

  async function generateNow() {
    generating = true;
    error = null;
    content = '';
    try {
      const res = await fetch('/api/chat/stream', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message: 'Erstelle mir jetzt meinen Weekly Review für diese Woche. Fasse zusammen was wichtig war, was ich erledigt habe, was offen ist, und gib mir Top 3 Prioritäten für nächste Woche.',
        }),
      });
      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        content += decoder.decode(value);
      }
    } catch (e) {
      error = e.message;
    } finally {
      generating = false;
    }
  }

  function getWeekNumber() {
    const d = new Date();
    d.setHours(0, 0, 0, 0);
    d.setDate(d.getDate() + 3 - (d.getDay() + 6) % 7);
    const week1 = new Date(d.getFullYear(), 0, 4);
    return 1 + Math.round(((d.getTime() - week1.getTime()) / 86400000 - 3 + (week1.getDay() + 6) % 7) / 7);
  }
</script>

<div class="max-w-3xl">
  <div class="flex items-center justify-between mb-6">
    <div>
      <h2 class="text-xl font-bold">Weekly Review</h2>
      <p class="text-sm text-gray-500 mt-0.5">KW {getWeekNumber()} · {new Date().getFullYear()}</p>
    </div>
    <button
      on:click={generateNow}
      disabled={generating}
      class="px-4 py-2 bg-brand-500 hover:bg-brand-600 disabled:opacity-50 rounded-xl text-sm font-medium transition-colors"
    >
      {generating ? 'Generiere...' : 'Jetzt erstellen'}
    </button>
  </div>

  {#if !content && !generating}
    <div class="bg-gray-900 rounded-xl p-6 border border-gray-800 text-center">
      <p class="text-gray-400 mb-2">Der Weekly Review wird automatisch jeden Sonntag um 18:00 Uhr erstellt</p>
      <p class="text-sm text-gray-600">und in deinen Obsidian-Vault gespeichert unter <code class="text-brand-400">Weekly Reviews/KW-XX-YYYY.md</code></p>
      <p class="text-sm text-gray-500 mt-4">Oder klick oben auf "Jetzt erstellen" für einen sofortigen Review.</p>
    </div>
  {/if}

  {#if content || generating}
    <div class="bg-gray-900 rounded-xl p-5 border border-gray-800">
      <pre class="whitespace-pre-wrap font-sans text-sm text-gray-200 leading-relaxed">
{content}{generating ? '▊' : ''}</pre>
    </div>
  {/if}

  {#if error}
    <p class="text-red-400 text-sm mt-4">{error}</p>
  {/if}
</div>
