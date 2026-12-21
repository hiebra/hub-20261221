# llm-wiki in Claude Code's cloud containers

A way to use [nvk/llm-wiki](https://github.com/nvk/llm-wiki) in the ephemeral
containers of Claude Code on the web. It has two parts:

- **This repository**: a template for your hub, and the only documentation.
- **[softalks/llm-wiki](https://github.com/softalks/llm-wiki)**: a fork of
  nvk/llm-wiki with the changes that Claude Code on the web needs to run it
  (see [The plugin fork](#the-plugin-fork)). It stops being needed when
  nvk/llm-wiki works there by itself.

## The problem

llm-wiki keeps your knowledge in a **hub**: a folder with topic wikis inside
`topics/`. It finds that folder through a path stored in
`~/.config/llm-wiki/config.json`.

On your own computer both stay where they are. In Claude Code on the web every
session starts in a new container: the hub folder and the configuration file
are gone when the session ends.

## The solution

- **The hub is a git repository.** It is cloned into every session that
  includes it, and what you add to it goes back through a branch and a pull
  request, like any other repository.
- **A setup script tells the plugin where the hub is.** It runs when the
  container starts, finds the hub among the session's repositories and writes
  its path to the configuration file.

This repository is a template for that hub: an empty one (`wikis.json`,
`_index.md`, `log.md`, `topics/`) plus this README.

## Set up, once per person

1. **Install the plugin.** In claude.ai, open **Plugins**, add the marketplace
   `https://github.com/softalks/llm-wiki`, open the plugin **wiki** and press
   **Add**.
   - Adding the marketplace does not install the plugin: you must also add
     the `wiki` plugin.
   - This repository is not a marketplace: do not add it there.
   - It only takes effect in **new** sessions.
2. **Create your hub.** On this repository's page, press **Use this
   template**, make the new repository **private** (the hub is personal), and
   install the [Claude GitHub App](https://github.com/apps/claude) on it.
3. **Create your environment** in Claude Code on the web, for example
   **LLM wiki** (any name works):
   - **Repository:** your hub, as the environment's predefined repository.
   - **Network:** the access your work needs (the setup script itself needs
     none).
   - **Setup script:** the block under [Setup script](#setup-script).

## Setup script

Paste this into the environment's settings (Setup script). It runs in every
new container, after the repositories are cloned and before Claude Code
starts:

```bash
#!/usr/bin/env bash
# llm-wiki: finds the hub among the session's repositories and configures it.
# A hub is a repository with _index.md and wikis.json at its root.
hub=/dev/null/hub   # means "no hub"
for d in */; do
  [ -f "$d/_index.md" ] && [ -f "$d/wikis.json" ] && hub="$PWD/${d%/}"
done
c=~/.config/llm-wiki/config.json
mkdir -p "${c%/*}"
[ -e "$c" ] || echo "{ \"hub_path\": \"$hub\" }" > "$c"
exit 0
```

- The hub must be in the session from the start: a repository added
  mid-session is not detected.
- If the session has no hub, llm-wiki is configured without one and nothing
  warns you.
- With two hubs in a session (for example, your hub and a clone of this
  template), the last one in alphabetical order is used.

## Every day

- Start the session in **LLM wiki**. Your hub is already selected.
- To work on a project, add it with the **"+"** button of the repository
  selector: that **adds** it next to the hub. A plain click, Enter or
  Shift+click **replace** the hub, leaving only the project; if that happens,
  open a new session and use "+".
- In the mobile app a session can only start with one repository. Start it
  with the hub, and once it is running ask Claude to add the project by its
  `owner/repo` name, saying whether it needs write access (for example,
  "add `<owner>/<project>` with write access"). Without that, a public
  repository may be cloned read-only. Only the hub has to be there from the
  start: the setup script never looks for the project.
- Claude pushes the hub's changes to the session's `claude/*` branch and you
  merge them through a pull request. Later sessions see only what is in
  `main`.

## Example: set up with Claude in Chrome

> [!TIP]
> The steps above can also be followed by Claude. This is an example, tested
> with Fable 5.2 Medium: with the
> [Claude in Chrome](https://claude.com/chrome) extension open on this page,
> the prompt below completed the whole set-up from scratch. Replace
> `<owner>/<hub>` and `<owner>/<project>` with the names you want.
>
> ```text
> Following the instructions on this page, create a Claude Code cloud session
> with nvk/llm-wiki support, using as hub a new repository in my GitHub
> account, <owner>/<hub>, to work with another repository, also new, called
> <owner>/<project>. Ask me to step in whenever you cannot go on because of
> access problems with the pages you need for your task.
> ```

## The plugin fork

[softalks/llm-wiki](https://github.com/softalks/llm-wiki) is nvk/llm-wiki with
one functional change, needed because claude.ai rejects plugins that ship
files under `bin/`:

- The bundled `llm-wiki` command moves from `claude-plugin/bin/` to
  `claude-plugin/scripts/`.
- A SessionStart hook (`claude-plugin/hooks/hooks.json`) adds that folder to
  `PATH`, so `llm-wiki` still runs by name.
- The commands that call it (`adapter`, `research`, `specialist`), the adapter
  reference, the sync scripts and one test point to the new location.

Everything else in the plugin behaves as in nvk/llm-wiki.
