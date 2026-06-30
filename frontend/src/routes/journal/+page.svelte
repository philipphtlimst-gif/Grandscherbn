<script>
  import { onMount } from 'svelte';

  let good = '';
  let difficult = '';
  let tomorrow = '';
  let saving = false;
  let saved = false;
  let error = null;
  let history = [];
  let showHistory = false;

  onMount(async () => {
    // Heutigen Eintrag laden falls vorhanden
    const res = await fetch('/api/journal/today');
    if (res.ok) {
      const data = await res.json();
      if (data) {
        good = data.good;
        difficult = data.difficult;
        tomorrow = data.tomorrow;
      }
    }
  });

  async function save() {
    if (!good.trim() && !difficult.trim() && !tomorrow.trim()) return;
    saving = true;
    error = null;
    try {
      const res = await fetch('/api/journal', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ good, difficult, tomorrow }),
      });
      if (res.ok) {
        saved = true;
        setTimeout(() => saved = false, 3000);
      }
    } catch (e) {
      error = e.message;
    } finally {
      saving = false;
    }
  }

  async function loadHistory() {
    const res = await fetch('/api/journal?limit=14');
    history = await res.json();
    showHistory = true;
  }

  function formatDate(dateStr) {
    return new Date(dateStr + 'T12:00:00').toLocaleDateString('de-AT', {
      weekday: 'long', day: 'numeric', month: 'long'
    });
  }
</script>

<div class="max-w-2xl">
  <div class="flex items-center justify-between mb-6">
    <div>
      <h2 class="text-xl font-bold">Tages-Journal</h2>
      <p class="text-sm text-gray-500 mt-0.5">
        {new Date().toLocaleDateString('de-AT', { weekday: 'long', day: 'numeric', month: 'long' })}
      </p>
    </div>
    <button
      on:click={loadHistory}
      class="text-sm text-gray-400 hover:text-white transition-colors"
    >
      Verlauf ansehen
    </button>
  </div>

  {#if !showHistory}
    <div class="space-y-5">
      <div>
        <label class="block text-sm font-medium text-green-400 mb-2">
          Was war heute gut?
        </label>
        <textarea
          bind:value={good}
          rows="3"
          placeholder="Schreib was dir heute gut gelaufen ist..."
          class="w-full bg-gray-800 border border-gray-700 rounded-xl px-4 py-3 text-sm resize-none focus:outline-none focus:border-green-500"
        ></textarea>
      </div>

      <div>
        <label class="block text-sm font-medium text-amber-400 mb-2">
          Was war schwierig oder nervig?
        </label>
        <textarea
          bind:value={difficult}
          rows="3"
          placeholder="Schreib was dich heute gestört hat..."
          class="w-full bg-gray-800 border border-gray-700 rounded-xl px-4 py-3 text-sm resize-none focus:outline-none focus:border-amber-500"
        ></textarea>
      </div>

      <div>
        <label class="block text-sm font-medium text-blue-400 mb-2">
          Was ist morgen wichtig?
        </label>
        <textarea
          bind:value={tomorrow}
          rows="3"
          placeholder="Top 3 für morgen..."
          class="w-full bg-gray-800 border border-gray-700 rounded-xl px-4 py-3 text-sm resize-none focus:outline-none focus:border-blue-500"
        ></textarea>
      </div>

      <div class="flex items-center gap-3">
        <button
          on:click={save}
          disabled={saving}
          class="px-6 py-2.5 bg-brand-500 hover:bg-brand-600 disabled:opacity-50 rounded-xl text-sm font-medium transition-colors"
        >
          {saving ? 'Speichere...' : 'In Obsidian speichern'}
        </button>
        {#if saved}
          <span class="text-sm text-green-400">✓ Gespeichert!</span>
        {/if}
        {#if error}
          <span class="text-sm text-red-400">{error}</span>
        {/if}
      </div>
    </div>
  {:else}
    <div class="space-y-4">
      <button
        on:click={() => showHistory = false}
        class="text-sm text-brand-500 hover:text-brand-400 mb-2"
      >
        ← Zurück zum heutigen Eintrag
      </button>
      {#each history as entry}
        <div class="bg-gray-900 rounded-xl p-4 border border-gray-800">
          <p class="text-sm font-medium text-gray-400 mb-3">{formatDate(entry.date)}</p>
          {#if entry.good}
            <p class="text-xs text-green-400 mb-1">Gut:</p>
            <p class="text-sm mb-2">{entry.good}</p>
          {/if}
          {#if entry.difficult}
            <p class="text-xs text-amber-400 mb-1">Schwierig:</p>
            <p class="text-sm mb-2">{entry.difficult}</p>
          {/if}
          {#if entry.tomorrow}
            <p class="text-xs text-blue-400 mb-1">Morgen:</p>
            <p class="text-sm">{entry.tomorrow}</p>
          {/if}
        </div>
      {/each}
    </div>
  {/if}
</div>
