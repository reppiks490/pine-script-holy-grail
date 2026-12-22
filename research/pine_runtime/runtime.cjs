// This child returns private comparison data on a pipe to check.py. No files are written.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const { PineTS, splitTickerModifier } = require("pinets");
const { validatePineScript } = require("pinescript-v6-validator");
const { source, bars, ha20, std60 } = JSON.parse(fs.readFileSync(0, "utf8"));
const minute = 60_000;
const symbol = "NQLOCAL";
const plots = [
    "1m Supertrend", "Confirmed 10m Heikin Ashi context",
    "Confirmed 20m Heikin Ashi context", "Confirmed 60m Supertrend",
];
globalThis.fetch = async () => { throw Error("This test uses only local data"); };

function candle(time, open, high, low, close, period = 1) {
    return { openTime: time, closeTime: time + period * minute, open, high, low, close, volume: 0 };
}

function synthetic() {
    const rows = [];
    let close = 20000;
    for (let day = 0; day < 4; day++) {
        const start = Date.UTC(2026, 8, 6 + day, 22);
        for (let t = 0; t < 1380; t++) {
            const i = rows.length, open = close;
            const value = 20000 + 130 * Math.sin(i / 112) + 45 * Math.cos(i / 23)
                + 19 * Math.sin(i / 4.1) + 12 * Math.sin(i * 0.77);
            close = Math.round(4 * value) / 4;
            rows.push(candle(start + t * minute, open, Math.max(open, close) + 1.25,
                Math.min(open, close) - 0.75, close));
        }
    }
    return rows;
}

function aggregate(rows, period, heikinAshi) {
    const output = [], step = period * minute;
    for (const row of rows) {
        const start = Math.floor(row.openTime / step) * step;
        const bar = output.at(-1);
        if (bar?.openTime !== start) {
            output.push(candle(start, row.open, row.high, row.low, row.close, period));
        } else {
            bar.high = Math.max(bar.high, row.high);
            bar.low = Math.min(bar.low, row.low);
            bar.close = row.close;
        }
    }
    if (heikinAshi) {
        let previous;
        for (const bar of output) {
            const open = previous ? (previous.open + previous.close) / 2 : (bar.open + bar.close) / 2;
            const close = (bar.open + bar.high + bar.low + bar.close) / 4;
            bar.open = open;
            bar.close = close;
            bar.high = Math.max(bar.high, open, close);
            bar.low = Math.min(bar.low, open, close);
            previous = bar;
        }
    }
    return output;
}

async function execute(script, rows, requests = {}, honorHA = true) {
    const provider = {
        configure() {},
        async getSymbolInfo() {
            return { ticker: symbol, tickerid: symbol, main_tickerid: symbol, root: "NQ",
                prefix: "LOCAL", type: "futures", timezone: "America/Chicago", session: "extended",
                currency: "USD", basecurrency: "USD", pointvalue: 20, minmove: 25, mintick: 0.25,
                mincontract: 1, pricescale: 100, volumetype: "base", country: "US" };
        },
        async getMarketData(id, timeframe, limit, from, to) {
            const ticker = splitTickerModifier(id), period = Number(timeframe);
            assert.equal(ticker.symbol, symbol);
            assert([1, 10, 20, 60].includes(period));
            const ha = period === 10 || period === 20;
            assert.equal(ticker.modifier, ha ? "heikinashi" : null);
            const exported = period === 20 ? ha20 : period === 60 ? std60 : null;
            let data = exported ? exported.map(row => candle(...row, period))
                : aggregate(rows, period, ha && honorHA);
            if (from != null) data = data.filter(x => x.openTime >= from);
            if (to != null) data = data.filter(x => x.openTime <= to);
            if (limit > 0) data = data.slice(-limit);
            requests[period] = { from, to, count: data.length };
            return data;
        },
    };
    const engine = new PineTS(provider, symbol, "1", rows.length);
    engine.setImportResolver(null);
    return engine.run(script);
}

async function controls(rows) {
    const broken = '//@version=6\nindicator("probe")\nplot(\n';
    await assert.rejects(execute(broken, rows.slice(0, 3)), /version 6.*Unexpected token/);
    const typo = '//@version=6\nindicator("probe")\nplot(close, colour=color.blue)';
    assert(validatePineScript(typo).some(d => d.message.includes("colour")));
    const check = `//@version=6
indicator("HA provider")
eth = ticker.modify(syminfo.tickerid, session=session.extended)
x = request.security(eth, "1", close)
y = request.security(ticker.heikinashi(eth), "20", close[1], lookahead=barmerge.lookahead_on)
plot(x,"ETH")
plot(y,"HA")`;
    for (const honorHA of [true, false]) {
        const requests = {};
        const result = await execute(check, rows.slice(0, 90), requests, honorHA);
        const data = result.plots.HA.data;
        assert.deepEqual(Object.keys(requests), ["1", "20"]);
        assert.equal(data.findIndex(d => Number.isFinite(d.value)), 20);
        assert.equal(data[20].value, honorHA ? 20030.25 : 20044);
    }

    // Reuse only the candidate's strategy declaration for the order-path probes.
    const header = source.split("// Lean research")[0].trim();
    assert(header.includes("strategy(") && !header.includes("strategy.entry("));
    const probe = header + `
if bar_index == 0
    strategy.entry("Long", strategy.long, qty=1)
    strategy.exit("Bracket", "Long", profit=8, loss=8)
`;
    const bar = (i, o=100, h=101, l=99, c=100) =>
        candle(Date.UTC(2026, 8, 8, 14) + i * minute, o, h, l, c);
    const cases = [
        ["target", bar(1, 100, 103, 99), bar(2), 1, 102.5],
        ["stop", bar(1, 100, 101, 98), bar(2), 1, 98],
        ["both, high closer", bar(1, 100, 103, 96), bar(2), 1, 102.5],
        ["both, low closer", bar(1, 100, 105, 98), bar(2), 1, 98],
        ["gap below stop", bar(1), bar(2, 96, 97, 95, 96), 2, 95.5],
        ["gap above limit", bar(1), bar(2, 105, 106, 104, 105), 2, 105],
    ];
    for (const [name, first, second, exit, price] of cases) {
        const { strategy } = await execute(probe, [bar(0), first, second, bar(3)]);
        const t = strategy.closedtrades[0];
        assert.deepEqual([t.entry_bar_index, t.entry_price, t.exit_bar_index, t.exit_price,
            t.commission, t.profit], [1, 100.5, exit, price, 5, (price - 100.5) * 20 - 5], name);
    }
    return { malformed_v6_rejected: true, typo_detected: true, ha_controls: 2, broker_controls: cases.length };
}

async function main() {
    assert.equal(source.split(/\r?\n/)[0], "//@version=6");
    assert.deepEqual(validatePineScript(source), []);
    const rows = bars ? bars.map(row => candle(...row)) : synthetic();
    const checks = bars ? null : await controls(rows);
    const requests = {};
    const context = await execute(source, rows, requests);
    assert.deepEqual(context.warnings ?? [], []);
    assert.deepEqual(Object.keys(requests), ["1", "10", "20", "60"]);
    const {closedtrades, opentrades, pending_orders} = context.strategy;
    assert.equal(opentrades.length + pending_orders.length, 0);
    const flags = ["BUY", "SELL"].map(s => context.plots[s + " order submitted"].data);
    assert.equal(flags.flat().filter(d => d.value).length, closedtrades.length);
    const ledger = closedtrades.map((t, i) => {
        const k = t.entry_bar_index;
        assert(flags[t.size === 1 ? 0 : 1][k - 1].value);
        assert.equal(t.entry_price, rows[k].open + 0.5 * t.size);
        assert.equal(t.commission, 5);
        assert.equal(t.profit, (t.exit_price - t.entry_price) * 20 * t.size - 5);
        if (i) assert(t.entry_time - closedtrades[i - 1].entry_time >= 360 * minute);
        return [t.entry_time / 1000, t.size, t.entry_price, t.exit_time / 1000, t.exit_price, t.profit];
    });
    const lines = plots.map(name => context.plots[name].data.map(d => d.value));
    if (!bars) assert.equal(ledger.length, 6);
    process.stdout.write(JSON.stringify({checks, requests, lines, ledger}));
}
main().catch(error => { console.error(error.message); process.exitCode = 1; });
