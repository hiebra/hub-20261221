---
title: "Sistema de plugins de Fetcharr"
category: concept
created: 2026-12-23
updated: 2026-12-23
tags: [fetcharr, plugins, classloader, jar, registry]
summary: "Ciclo de vida de plugins: plugin.yaml, PluginClassLoader child-first con lista parent-first, resolución de exports entre plugins, manifiestos remotos con SHA-256 y Registry por clase."
sources:
  - "raw/repos/2026-12-23-fetcharr-0001-ac8e4f8225a0.md"
volatility: warm
confidence: high
aliases: [PluginManagerImpl, PluginClassLoader, plugin.yaml de fetcharr]
---

Fetcharr carga plugins como JARs con un descriptor `plugin.yaml` dentro, cada uno con su `URLClassLoader` aislado, y ofrece un `Registry` para que un plugin publique APIs que otros consumen. Núcleo en `fetcharr@ac8e4f8225a0c736460951544d8a485199cb19fd:App/src/main/java/me/egg82/fetcharr/api/model/plugin/PluginManagerImpl.java`.

## Ciclo de vida

`Plugin` (`API/src/main/java/me/egg82/fetcharr/api/plugin/Plugin.java`) define `init(PluginContext)` → `start()` → `stop()`. El orden importa: `Main` construye `PluginManagerImpl` (que escanea y carga JARs) y solo después llama `init()` y `start()` "para que puedan verse entre ellos". `init()` crea por plugin `PLUGIN_DIR/data/<id>` y `CONFIG_DIR/plugin/<id>`; un fallo en `init()` **desactiva y retira** el plugin; un fallo en `start()` solo se loguea (el comentario lo explicita). `shutdown()` llama `stop()` y cierra cada `ClassLoader`. Ambas fases son idempotentes vía `AtomicBoolean` (`initialized`, `started`).

## Descriptor plugin.yaml

Rutas buscadas en el JAR, en orden: `plugin.yaml`, `plugin.yml`, `META-INF/plugin.yaml`, `META-INF/plugin.yml` (`EnabledPluginImpl.java`). Campos: `id` (obligatorio, debe casar `[a-z0-9._-]+`), `name`, `description` (opcional), `authors` (lista opcional), `version`, `class`, `exports` (lista opcional). Un `id` repetido descarta el JAR con warn. Ejemplo real: el propio plugin Webhook (`Webhook/src/main/resources/plugin.yaml`, `id: webhook`, `exports: [me.egg82.fwebhook.api]`; la versión la inyecta Maven con `${webhook.version}`).

## Classloading

- `PluginClassLoader extends URLClassLoader`, registrado como parallel-capable, con **child-first** salvo prefijos parent-first definidos en `PluginManagerImpl.LOADER_POLICY`: `java.`, `javax.`, `jdk.`, `sun.`, `org.slf4j.`, `org.jetbrains.annotations.`, `org.spongepowered.configurate.`, `me.egg82.fetcharr.api.` (la API compartida garantiza que `Plugin` y `FetcharrEvent` sean la misma `Class` en todos).
- Si una clase no está en el propio JAR, el resolver (`PluginManagerImpl.resolveClass`) busca en otros plugins cuyos `exports` casen por igualdad exacta o prefijo de paquete (`className.equals(e) || className.startsWith(e + ".")`) y delega a `loadExportedClass()` del exportador. Sin proveedor, cae al parent.
- `getResource(s)` fusionan resultados locales y del parent. `ExportResolver.java` es una interfaz vacía (vestigial).
- Instanciación del plugin: `Class.forName(className, true, classLoader).asSubclass(Plugin.class).getDeclaredConstructor().newInstance()`; los fallos se envuelven en `PluginLoadException` (guarda el jarFile) y el loader del plugin se cierra.

## Descarga remota de plugins

El constructor procesa cuatro manifiestos opcionales en `CONFIG_DIR`: `plugins.yaml`, `plugins.yml`, `plugin.yaml`, `plugin.yml`. Cada entrada bajo `plugins:` tiene `url` + `filename` (+ `sha256` opcional) o `manifest` (URL de un manifiesto remoto anidado, procesado recursivamente con deduplicación de URLs vistas) (`PluginManagerImpl.readManifest`). La descarga va a `<filename>.tmp`, verifica SHA-256 (se omite la descarga si el fichero ya instalado casa; se borra el tmp si no casa) y se muda al destino con `ATOMIC_MOVE`; buffer de 8192 y streaming directo de Unirest.

## PluginContext y Registry

`PluginContext` expone `dataDir()`, `configDir()` y `pluginJarFile()` (`PluginContextImpl`). El `Registry` (`RegistryImpl`) es un `ConcurrentMap<Class, List<RegistryEntry>>` copy-on-write: `register(owner, type, value)` rechaza valores no instanciables del tipo, deduplica por identidad (`==` de owner y value), `getFirst(type)` devuelve el primero registrado, `getAll(type)` un `PVector` ordenado (TreePVector), `unregister(owner, type)`/`unregisterAll(owner)` por identidad de plugin. Combinado con `exports`, "un plugin puede proveer una API a otro" (javadoc de `Registry.java`): el patrón canónico lo demuestra el plugin Webhook, que registra `WebhookAPI.class` en el registry **y** en su propio `WebhookAPIProvider` (reflexión sobre métodos privados, clon del truco de `APIRegistrationUtil` de Fetcharr).

## See Also

- [[fetcharr-arquitectura-y-flujo-principal|Fetcharr: arquitectura y flujo principal]] ([Fetcharr: arquitectura y flujo principal](../topics/fetcharr-arquitectura-y-flujo-principal.md)) — dónde se engancha la carga en el arranque.
- [[sistema-de-eventos|Sistema de eventos]] ([Sistema de eventos](../concepts/sistema-de-eventos.md)) — el canal de intervención de los plugins.
- [[sistema-de-webhooks|Plugin Webhook (Discord/Notifiarr)]] ([Plugin Webhook (Discord/Notifiarr)](../concepts/sistema-de-webhooks.md)) — plugin de referencia que usa todo esto.
- [[configuracion-de-fetcharr|Configuración de Fetcharr]] ([Configuración de Fetcharr](../references/configuracion-de-fetcharr.md)) — `PLUGIN_DIR`, `CONFIG_DIR`.

## Sources

- [Baseline: fetcharr @ ac8e4f8225a0](<../../raw/repos/2026-12-23-fetcharr-0001-ac8e4f8225a0.md>) — rutas de los archivos citados, leídos del working tree en ese commit.