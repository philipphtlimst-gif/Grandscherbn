<script>
  import { onMount } from 'svelte';

  let dashboard = null;
  let loading = true;
  let error = null;

  onMount(async () => {
    try {
      const res = await fetch('/api/dashboard');
      dashboard = await res.json();
    } catch (e) {
      error = e.message;
    } finally {
      loading = false;
    }
  });

  function formatTime(iso) {
    return new Date(iso).toLocaleTimeString('de-AT', { hour: '2-digit', minute: '2-digit' });
  }

  function formatDate(iso) {
    return new Date(iso).toLocaleDateString('de-AT', { weekday: 'long', day: 'numeric', month: 'long' });
  }
</script>

<div class="max-w-4xl">
  {#if loading}
    <p class="text-gray-500">Lade Dashboard...</p>
  {:else if error}
    <p class="text-red-400">Fehler: {error}</p>
  {:else}
    <div class="mb-6">
      <h2 class="text-2xl font-bold">{formatDate(dashboard.date + 'T12:00:00')}</h2>
      {#if dashboard.unread_messages > 0}
        <p class="text-sm text-amber-400 mt-1">{dashboard.unread_messages} ungelesene Nachricht{dashboard.unread_messages !== 1 ? 'en' : ''}</p>
      {/if}
    </div>

    <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
      <!-- Termine heute -->
      <div class="bg-gray-900 rounded-xl p-4 border border-gray-800">
        <h3 class="font-semibold text-gray-300 mb-3">Termine heute</h3>
        {#if dashboard.events.length === 0}
          <p class="text-gray-600 text-sm">Keine Termine</p>
        {:else}
          <ul class="space-y-2">
            {#each dashboard.events as event}
              <li class="flex gap-3">
                <span class="text-brand-500 font-mono text-sm w-12 shrink-0">
                  {event.all_day ? 'ganzt.' : formatTime(event.start)}
                </span>
                <div>
                  <p class="text-sm font-medium">{event.title}</p>
                  {#if event.location}
                    <p class="text-xs text-gray-500">{event.location}</p>
                  {/if}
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
            {#each dashboard.reminders as rem}
              <li class="flex items-start gap-2">
                <span class="text-gray-600 mt-0.5">○</span>
                <div>
                  <p class="text-sm">{rem.title}</p>
                  {#if rem.due}
                    <p class="text-xs text-gray-500">{new Date(rem.due).toLocaleDateString('de-AT')}</p>
                  {/if}
                </div>
              </li>
            {/each}
          </ul>
        {/if}
      </div>
    </div>
  {/if}
</div>
