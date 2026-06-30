<script>
  import { onMount } from 'svelte';

  let dashboard = null;
  let weather = null;
  let loading = true;
  let error = null;

  // Quick-Chat
  let quickInput = '';
  let quickAnswer = '';
  let quickLoading = false;

  onMount(async () => {
    try {
      const [dashRes, weatherRes] = await Promise.all([
        fetch('/api/dashboard'),
        fetch('/api/weather').catch(() => null),
      ]);
      dashboard = await dashRes.json();
      if (weatherRes?.ok) weather = await weatherRes.json();
    } catch (e) {
      error = e.message;
    } finally {
      loading = false;
    }
  });

  function formatTime(iso) {
    return new Date(iso).toLocaleTimeString('de-AT', { hour: '2-digit', minute: '2-digit' });
  }

  function greeting() {
    const h = new Date().getHours();
    if (h < 12) return 'Guten Morgen';
    if (h < 17) return 'Guten Tag';
    if (h < 21) return 'Guten Abend';
    return 'Gute Nacht';
  }

  function todayLabel() {
    return new Date().toLocaleDateString('de-AT', {
      weekday: 'long', day: 'numeric', month: 'long', year: 'numeric'
    });
  }

  async function quickAsk() {
    if (!quickInput.trim() || quickLoading) return;
    const q = quickInput;
    quickInput = '';
    quickAnswer = '';
    quickLoading = true;
    try {
      const res = await fetch('/api/chat/stream', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: q }),
      });
      const reader = res.body.getReader();
      const dec = new TextDecoder();
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        quickAnswer += dec.decode(value);
      }
    } finally {
      quickLoading = false;
    }
  }

  function quickKey(e) {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); quickAsk(); }
  }
</script>

<div class="max-w-4xl">
  {#if loading}
    <div class="flex items-center gap-3 text-gray-500">
      <div class="w-4 h-4 border-2 border-brand-500 border-t-transparent rounded-full animate-spin"></div>
      Lade Dashboard...
    </div>
  {:else if error}
    <p class="text-red-400">Fehler: {error}</p>
  {:else}
    <!-- Header -->
    <div class="mb-6">
      <h2 class="text-2xl font-bold">{greeting()}, Philipp</h2>
      <p class="text-gray-500 mt-0.5">{todayLabel()}</p>
    </div>

    <!-- Status-Chips -->
    <div class="flex gap-2 flex-wrap mb-6">
      {#if dashboard.unread_messages > 0}
        <a href="/messages" class="inline-flex items-center gap-1.5 px-3 py-1.5 bg-amber-900/40 border border-amber-700/50 rounded-full text-xs text-amber-400 hover:bg-amber-900/60 transition-colors">
          <span class="w-1.5 h-1.5 rounded-full bg-amber-400"></span>
          {dashboard.unread_messages} ungelesene Nachrichten
        </a>
      {:else}
        <span class="inline-flex items-center gap-1.5 px-3 py-1.5 bg-gray-900 border border-gray-800 rounded-full text-xs text-gray-500">
          Keine neuen Nachrichten
        </span>
      {/if}

      {#if weather && !weather.error}
        <span class="inline-flex items-center gap-1.5 px-3 py-1.5 bg-gray-900 border border-gray-800 rounded-full text-xs text-gray-300">
          {weather.temp}°C · {weather.description}
        </span>
        <span class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs
          {weather.moto_ok ? 'bg-green-900/30 border border-green-800/40 text-green-400' : 'bg-red-900/30 border border-red-800/40 text-red-400'}">
          {weather.moto_ok ? '🏍️ Motorrad OK' : '🚂 Zug empfohlen'}
        </span>
      {/if}
    </div>

    <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
      <!-- Termine heute -->
      <div class="bg-gray-900 rounded-xl p-4 border border-gray-800">
        <div class="flex items-center justify-between mb-3">
          <h3 class="font-semibold text-gray-300">Termine heute</h3>
          <a href="/calendar" class="text-xs text-brand-500 hover:text-brand-400">Alle →</a>
        </div>
        {#if dashboard.events.length === 0}
          <p class="text-gray-600 text-sm">Keine Termine heute</p>
        {:else}
          <ul class="space-y-2.5">
            {#each dashboard.events as event}
              <li class="flex gap-3">
                <span class="text-brand-500 font-mono text-sm w-12 shrink-0 pt-0.5">
                  {event.all_day ? 'ganzt.' : formatTime(event.start)}
                </span>
                <div class="min-w-0">
                  <p class="text-sm font-medium truncate">{event.title}</p>
                  {#if event.location}
                    <p class="text-xs text-gray-500 truncate">📍 {event.location}</p>
                  {/if}
                  <p class="text-xs text-gray-700">{event.calendar}</p>
                </div>
              </li>
            {/each}
          </ul>
        {/if}
      </div>

      <!-- Erinnerungen -->
      <div class="bg-gray-900 rounded-xl p-4 border border-gray-800">
        <h3 class="font-semibold text-gray-300 mb-3">Offene Erinnerungen</h3>
        {#if dashboard.reminders.length === 0}
          <p class="text-gray-600 text-sm">Alles erledigt!</p>
        {:else}
          <ul class="space-y-2">
            {#each dashboard.reminders.slice(0, 8) as rem}
              <li class="flex items-start gap-2">
                <span class="text-gray-600 mt-0.5 shrink-0">○</span>
                <div class="min-w-0">
                  <p class="text-sm truncate">{rem.title}</p>
                  <p class="text-xs text-gray-600">{rem.list}</p>
                  {#if rem.due}
                    <p class="text-xs text-amber-500">{new Date(rem.due).toLocaleDateString('de-AT')}</p>
                  {/if}
                </div>
              </li>
            {/each}
            {#if dashboard.reminders.length > 8}
              <li class="text-xs text-gray-600 pl-4">+ {dashboard.reminders.length - 8} weitere</li>
            {/if}
          </ul>
        {/if}
      </div>

      <!-- Quick Chat -->
      <div class="bg-gray-900 rounded-xl p-4 border border-gray-800 md:col-span-2">
        <h3 class="font-semibold text-gray-300 mb-3">Schnellfrage an die KI</h3>
        <div class="flex gap-2">
          <input
            bind:value={quickInput}
            on:keydown={quickKey}
            placeholder="Was willst du wissen?"
            class="flex-1 bg-gray-800 border border-gray-700 rounded-xl px-4 py-2.5 text-sm focus:outline-none focus:border-brand-500"
          />
          <button
            on:click={quickAsk}
            disabled={quickLoading}
            class="px-4 py-2.5 bg-brand-500 hover:bg-brand-600 disabled:opacity-50 rounded-xl text-sm font-medium transition-colors"
          >
            Fragen
          </button>
        </div>
        {#if quickAnswer || quickLoading}
          <div class="mt-3 text-sm text-gray-200 bg-gray-800 rounded-xl p-3">
            <pre class="whitespace-pre-wrap font-sans">{quickAnswer}{quickLoading ? '▊' : ''}</pre>
          </div>
        {/if}
      </div>
    </div>
  {/if}
</div>
