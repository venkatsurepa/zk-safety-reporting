-- wrk2 driver script for /verify load testing.
-- Pre-loads up to 1000 proof bodies from PROOFS_DIR (default ./proofs) and
-- selects one uniformly at random per request.
--
-- Usage:
--   PROOFS_DIR=./proofs wrk2 -t8 -c200 -d300s -R1000 \
--       -s wrk2_script.lua http://verifier-host:8000/

local proofs_dir = os.getenv("PROOFS_DIR") or "./proofs"
local proofs = {}

for i = 0, 999 do
    local f = io.open(string.format("%s/proof_%04d.json", proofs_dir, i), "r")
    if f then
        table.insert(proofs, f:read("*a"))
        f:close()
    end
end

if #proofs == 0 then
    error("No proofs in " .. proofs_dir .. " (run generate_proofs.js first)")
end

math.randomseed(os.time())

request = function()
    local body = proofs[math.random(#proofs)]
    return wrk.format(
        "POST",
        "/verify",
        {["Content-Type"] = "application/json"},
        body
    )
end
