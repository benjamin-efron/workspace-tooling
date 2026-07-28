local M = {}

local AEROSPACE = '/opt/homebrew/bin/aerospace'
local TMUX_BIN  = '/opt/homebrew/bin/tmux'

-- ── Layout ────────────────────────────────────────────────────────────────────
local W        = 560
local HEADER_H = 52
local ITEM_H   = 52
local PAD      = 20
local MARGIN_R = 20
local MARGIN_T = 40
local CORNER_R = 14

-- ── Colors (CSS rgba strings) ───────────────────────────────────────────────────
local C_BG_IDLE  = 'rgba(20,20,26,0.88)'
local C_BG_FOCUS = 'rgba(13,31,64,0.94)'
local C_SEL      = 'rgba(46,97,166,1.0)'
local C_HEADER   = 'rgba(191,217,255,1.0)'
local C_TEXT     = 'rgba(255,255,255,0.9)'
local C_DIM      = 'rgba(128,128,128,1.0)'

-- ── State ─────────────────────────────────────────────────────────────────────
local HIDDEN  = 'hidden'
local VISIBLE = 'visible'   -- notification arrived, not keyboard-focused
local FOCUSED = 'focused'

-- Each entry: {session_id, label, workspace, tmux_pane, window_id}
local notifications = {}
local state         = HIDDEN
local selectedIdx   = 1

-- The webview is stored in a global so reloads destroy the previous instance.
if _G._cnHudWebview then
    pcall(function() _G._cnHudWebview:delete() end)
    _G._cnHudWebview = nil
end
local webview = nil

-- ── Helpers ───────────────────────────────────────────────────────────────────
local function clamp(v, lo, hi) return math.max(lo, math.min(hi, v)) end

local function focusedScreen()
    local win = hs.window.focusedWindow()
    if win then return win:screen() end
    return hs.screen.mainScreen()
end

local function escapeHtml(s)
    return (tostring(s):gsub('[&<>"]', {
        ['&'] = '&amp;', ['<'] = '&lt;', ['>'] = '&gt;', ['"'] = '&quot;',
    }))
end

local function buildHtml()
    local n  = #notifications
    local bg = state == FOCUSED and C_BG_FOCUS or C_BG_IDLE

    local items = {}
    if n == 0 then
        items[#items+1] = '<div class="empty">No pending sessions</div>'
    else
        for i, notif in ipairs(notifications) do
            local sel = (state == FOCUSED and i == selectedIdx)
            items[#items+1] = string.format(
                '<div class="item%s">%s</div>',
                sel and ' sel' or '', escapeHtml(notif.label))
        end
    end

    return string.format([[
<!DOCTYPE html>
<html>
<head>
<style>
  html, body { margin:0; padding:0; background:transparent; overflow:hidden; }
  #hud {
    width:%dpx; box-sizing:border-box;
    background:%s; border-radius:%dpx;
    font-family:-apple-system, Helvetica, sans-serif;
    -webkit-user-select:none;
  }
  #header {
    font-size:20px; font-weight:bold; color:%s;
    padding:14px %dpx 0 %dpx; height:26px;
  }
  .empty {
    font-size:17px; color:%s; text-align:center;
    height:%dpx; line-height:%dpx;
  }
  .item {
    font-size:18px; font-weight:bold; color:%s;
    height:%dpx; line-height:%dpx; padding:0 %dpx;
    box-sizing:border-box;
  }
  .item.sel { background:%s; border-radius:6px; }
</style>
</head>
<body>
  <div id="hud">
    <div id="header">%s</div>
    %s
  </div>
  <script>
    document.addEventListener('keydown', function (e) {
      var action = null;
      if (e.key === 'j') action = 'down';
      else if (e.key === 'k') action = 'up';
      else if (e.key === 'd') action = 'dismiss';
      else if (e.key === 'Enter') action = 'select';
      if (action) {
        e.preventDefault();
        window.webkit.messageHandlers.cn.postMessage({action: action});
      }
    });
  </script>
</body>
</html>
]], W, bg, CORNER_R,
    C_HEADER, PAD, PAD,
    C_DIM, ITEM_H - 8, ITEM_H - 8,
    C_TEXT, ITEM_H, ITEM_H, PAD,
    C_SEL,
    n > 0 and ('Claude  (' .. n .. ')') or 'Claude',
    table.concat(items))
end

-- Forward-declared so the usercontent callback (wired up in ensureWebview,
-- called lazily on first show) can call back into them.
local render, hide, navigate

local function ensureWebview()
    if webview then return end

    local ucc = hs.webview.usercontent.new('cn')
    ucc:setCallback(function(message)
        local action = message.body and message.body.action
        if action == 'down' then
            selectedIdx = clamp(selectedIdx + 1, 1, math.max(#notifications, 1))
            render()
        elseif action == 'up' then
            selectedIdx = clamp(selectedIdx - 1, 1, math.max(#notifications, 1))
            render()
        elseif action == 'dismiss' then
            if #notifications > 0 then
                table.remove(notifications, selectedIdx)
                selectedIdx = clamp(selectedIdx, 1, math.max(#notifications, 1))
                if #notifications == 0 then hide() else render() end
            end
        elseif action == 'select' then
            if #notifications > 0 then
                navigate(notifications[selectedIdx])
            end
        end
    end)

    webview = hs.webview.new({x = 0, y = 0, w = W, h = HEADER_H}, {}, ucc)
    _G._cnHudWebview = webview

    -- Borderless (default) + nonactivating so showing/focusing this panel
    -- doesn't bring other Hammerspoon windows forward with it.
    webview:windowStyle({'nonactivating'})
    webview:transparent(true)
    webview:level(hs.drawing.windowLevels.overlay)

    -- Real keyboard focus is gated by allowTextEntry (it backs
    -- canBecomeKeyWindow) rather than by show()/hide() — this is how the HUD
    -- can be shown passively (VISIBLE) without stealing focus, and only grabs
    -- real key-window/keyboard status when explicitly toggled to FOCUSED.
    -- Deliberately not using webview:hswindow():focus() here — that path
    -- (hs.window.allWindows()) is a documented Hammerspoon bug that can
    -- beachball the app (hammerspoon/hammerspoon#3073, #905).
    webview:allowTextEntry(false)

    webview:windowCallback(function(action, _wv, focusState)
        if action == 'focusChange' and focusState == false and state == FOCUSED then
            -- Real OS focus moved elsewhere (e.g. cmd-tab) — drop back to a
            -- passive, non-capturing display instead of showing a stale
            -- "focused" selection UI that no longer actually has keyboard focus.
            state = VISIBLE
            render()
        end
    end)
end

render = function()
    if state == HIDDEN then
        if webview then webview:hide() end
        return
    end

    ensureWebview()

    local sf = focusedScreen():frame()
    local n  = #notifications
    local h  = HEADER_H + math.max(n, 1) * ITEM_H + 8

    webview:size({w = W, h = h})
    webview:topLeft({x = sf.x + sf.w - W - MARGIN_R, y = sf.y + MARGIN_T})
    webview:html(buildHtml())
    webview:allowTextEntry(state == FOCUSED)
    webview:show()
end

hide = function()
    state = HIDDEN
    render()
end

navigate = function(notif)
    print('cn navigate: ws=' .. tostring(notif.workspace) .. ' pane=' .. tostring(notif.tmux_pane)
        .. ' winId=' .. tostring(notif.window_id))

    -- Phase 3: switch to the tmux window (called after phase 1/2 completes).
    local function phase3()
        print('cn phase3: tmux switch')
        if notif.tmux_pane ~= '' then
            hs.timer.doAfter(0.10, function()
                hs.task.new(TMUX_BIN, nil,
                    {'switch-client', '-t', notif.tmux_pane}):start()
            end)
        end
    end

    -- Phase 2: navigate to the workspace. Only used as a fallback when no
    -- window-id was resolved — when phase 1 runs, `focus --window-id` already
    -- switches to the window's workspace/monitor as a side effect, and issuing
    -- a redundant `workspace` call after it caused a focus/revert flash.
    local function phase2()
        print('cn phase2: aerospace workspace ' .. tostring(notif.workspace))
        hs.task.new(AEROSPACE, function() phase3() end,
            {'workspace', notif.workspace}):start()
    end

    -- Phase 1: focus the monitor by focusing the exact terminal window that fired
    -- this notification (resolved by notify.py), via AeroSpace's own `focus`
    -- command so its internal state stays consistent (not hs.window():focus()).
    local function phase1()
        if notif.window_id then
            print('cn phase1: aerospace focus --window-id ' .. tostring(notif.window_id))
            hs.task.new(AEROSPACE, function() phase3() end,
                {'focus', '--window-id', tostring(notif.window_id)}):start()
        else
            print('cn phase1: no window_id, skipping to phase2')
            phase2()
        end
    end
    phase1()

    -- Clear all notifications for this session and hide
    local sid  = notif.session_id
    local kept = {}
    for _, n in ipairs(notifications) do
        if n.session_id ~= sid then kept[#kept+1] = n end
    end
    notifications = kept
    selectedIdx   = clamp(selectedIdx, 1, math.max(#notifications, 1))
    hide()
end

-- ── Public API ────────────────────────────────────────────────────────────────

function M.addFromFile(path)
    local f = io.open(path, 'r')
    if not f then return end
    local content = f:read('*all')
    f:close()
    os.remove(path)

    local data = hs.json.decode(content)
    if not data or not data.session_id then return end

    local label = data.label or data.session_id:sub(1, 12)

    local kept = {}
    for _, n in ipairs(notifications) do
        if n.session_id ~= data.session_id then kept[#kept+1] = n end
    end
    table.insert(kept, 1, {
        session_id = data.session_id,
        label      = label,
        workspace  = data.workspace or '',
        tmux_pane  = data.tmux_pane or '',
        window_id  = data.window_id,
    })
    notifications = kept
    selectedIdx   = 1

    -- Show as visible-unfocused if currently hidden; don't steal focus
    if state == HIDDEN then state = VISIBLE end
    render()
end

function M.toggle()
    if state == FOCUSED then
        hide()
    else
        -- HIDDEN or VISIBLE → FOCUSED
        state = FOCUSED
        render()
    end
end

-- Hyper-n toggles the HUD
hs.hotkey.bind({'cmd','ctrl','alt','shift'}, 'n', function() M.toggle() end)

-- Watch for notification files dropped by the Claude Code hook.
-- Using pathwatcher avoids the hs -c IPC recursion problem.
-- Stored in _G so Lua's GC doesn't collect the FSEvents stream after module load.
local NOTIFY_DIR = os.getenv('HOME') .. '/.hammerspoon/notifications'
hs.fs.mkdir(NOTIFY_DIR)
if _G._cnNotifyWatcher then pcall(function() _G._cnNotifyWatcher:stop() end) end
_G._cnNotifyWatcher = hs.pathwatcher.new(NOTIFY_DIR, function(paths)
    for _, path in ipairs(paths) do
        if path:match('%.json$') then
            M.addFromFile(path)
        end
    end
end)
_G._cnNotifyWatcher:start()

return M
