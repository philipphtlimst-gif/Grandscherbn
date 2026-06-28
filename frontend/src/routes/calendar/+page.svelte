<script>
  import { onMount } from 'svelte';

  let events = [];
  let loading = true;

  onMount(async () => {
    const res = await fetch('/api/dashboard');
    const data = await res.json();
    events = data.events;
    loading = false;
  });

  function formatTime(iso) {
    return new Date(iso).toLocaleTimeString('de-AT', { hour: '2-digit', minute: '2-digit' });
  }
</script>

<div class="max-w-3xl">
  <h2 class="text-xl font-bold mb-4">Kalender</h2>

  {#if loading}
    <p class="text-gray-500 text-sm">Lade Termine...</p>
  {:else if events.length === 0}
    <p class="text-gray-600 text-sm">Keine Termine heute</p>
  {:else}
    <div class="space-y-3">
      {#each events as event}
        <div class="bg-gray-900 rounded-xl p-4 border border-gray-800 flex gap-4">
          <div class="text-brand-500 font-mono text-sm w-16 shrink-0 pt-0.5">
            {event.all_day ? 'ganzt.' : formatTime(event.start)}
          </div>
          <div>
            <p class="font-medium">{event.title}</p>
            <p class="text-xs text-gray-500">{event.calendar}</p>
            {#if event.location}
              <p class="text-xs text-gray-400 mt-1">📍 {event.location}</p>
            {/if}
          </div>
        </div>
      {/each}
    </div>
  {/if}
</div>
