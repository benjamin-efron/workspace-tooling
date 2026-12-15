local M = {}

local FLASH_COLOR    = {alpha = 0.9, red = 0.3, green = 0.75, blue = 1.0}
local FLASH_WIDTH    = 4
local FLASH_DURATION = 0.2
local COOLDOWN       = 0.3

local lastFlash   = 0
local activeCanvas = nil
local activeTimer  = nil

-- Look up a window's frame via the window server (CGWindowList). Unlike
-- hs.window.focusedWindow()/win:frame(), this doesn't message the owning app, so it
-- can't block Hammerspoon's main thread when that app is unresponsive.
local function frameForWindow(windowId)
    for _, w in ipairs(hs.window.list(true) or {}) do
        if w.kCGWindowNumber == windowId then
            local b = w.kCGWindowBounds
            return {x = b.X, y = b.Y, w = b.Width, h = b.Height}
        end
    end
end

-- windowId is the AeroSpace window id, which is the macOS CGWindowID.
function M.show(windowId)
    local now = hs.timer.secondsSinceEpoch()
    if now - lastFlash < COOLDOWN then return end
    lastFlash = now

    if activeTimer  then activeTimer:stop();  activeTimer  = nil end
    if activeCanvas then activeCanvas:delete(); activeCanvas = nil end

    local frame = frameForWindow(windowId)
    if not frame then return end

    local inset = FLASH_WIDTH / 2
    local canvas = hs.canvas.new(frame)
    canvas[1] = {
        type        = "rectangle",
        action      = "stroke",
        strokeColor = FLASH_COLOR,
        strokeWidth = FLASH_WIDTH,
        frame       = {x = inset, y = inset, w = frame.w - FLASH_WIDTH, h = frame.h - FLASH_WIDTH},
    }
    canvas:level(hs.canvas.windowLevels.overlay)
    canvas:show()

    activeCanvas = canvas
    activeTimer  = hs.timer.doAfter(FLASH_DURATION, function()
        canvas:delete()
        activeCanvas = nil
        activeTimer  = nil
    end)
end

return M
