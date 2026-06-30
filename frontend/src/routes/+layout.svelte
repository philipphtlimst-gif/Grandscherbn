<script>
  import '../app.css';
  import { page } from '$app/stores';

  const nav = [
    { href: '/',           label: 'Dashboard',    icon: '🏠' },
    { href: '/chat',       label: 'Chat',          icon: '🤖' },
    { href: '/messages',   label: 'Nachrichten',  icon: '💬' },
    { href: '/notes',      label: 'Vault',         icon: '📝' },
    { href: '/calendar',   label: 'Kalender',      icon: '📅' },
    { href: '/transport',  label: 'Transport',     icon: '🚂' },
    { href: '/contacts',   label: 'Kontakte',      icon: '👥' },
    { href: '/journal',    label: 'Journal',       icon: '✍️' },
    { href: '/weekly',     label: 'Weekly Review', icon: '📊' },
  ];

  let showJournalBanner = false;

  // Abends um 21:00 Banner zeigen
  function checkJournalTime() {
    const h = new Date().getHours();
    if (h >= 21 && h < 23) showJournalBanner = true;
  }
  checkJournalTime();
  setInterval(checkJournalTime, 60_000);
</script>

<div class="flex h-screen overflow-hidden">
  <!-- Sidebar -->
  <aside class="w-52 bg-gray-900 border-r border-gray-800 flex flex-col shrink-0">
    <div class="p-4 border-b border-gray-800">
      <h1 class="text-base font-bold text-brand-500">Grandscherbn</h1>
      <p class="text-xs text-gray-600 mt-0.5">Philipps Life OS</p>
    </div>
    <nav class="flex-1 p-2 space-y-0.5 overflow-y-auto">
      {#each nav as item}
        <a
          href={item.href}
          class="flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm transition-colors
            {$page.url.pathname === item.href
              ? 'bg-brand-500/20 text-brand-400 font-medium'
              : 'text-gray-400 hover:bg-gray-800 hover:text-white'}"
        >
          <span class="text-base leading-none">{item.icon}</span>
          <span>{item.label}</span>
          {#if item.href === '/journal' && showJournalBanner}
            <span class="ml-auto w-2 h-2 rounded-full bg-green-400 animate-pulse"></span>
          {/if}
        </a>
      {/each}
    </nav>
    <div class="p-3 border-t border-gray-800 text-xs text-gray-700">
      Alles lokal · Kein Cloud
    </div>
  </aside>

  <!-- Main content -->
  <div class="flex-1 flex flex-col min-w-0">
    <!-- Journal-Banner um 21:00 -->
    {#if showJournalBanner && $page.url.pathname !== '/journal'}
      <div class="bg-green-900/30 border-b border-green-800/50 px-6 py-2 flex items-center justify-between text-sm">
        <span class="text-green-400">✍️ Zeit für dein Abend-Journal — wie war dein Tag?</span>
        <div class="flex gap-3">
          <a href="/journal" class="text-green-300 hover:text-green-100 font-medium">Jetzt schreiben</a>
          <button on:click={() => showJournalBanner = false} class="text-green-600 hover:text-green-400">✕</button>
        </div>
      </div>
    {/if}

    <main class="flex-1 overflow-auto p-6">
      <slot />
    </main>
  </div>
</div>
