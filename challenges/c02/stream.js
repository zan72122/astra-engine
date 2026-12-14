// Instantaneous streamlines. Each jittered seed and its tint are fixed across runs.
function drawStreamlines(canvas, velocity) {
    // Keep thousands of short paths off the WebGL queue on software GPUs.
    const ctx = canvas.getContext("2d", {willReadFrequently:true});
    ctx.save();
    ctx.setTransform(canvas.width / 96, 0, 0, canvas.height / 54, 0, 0);
    const depth = ctx.createRadialGradient(49, 27, 0, 49, 27, 55);
    depth.addColorStop(0, "#0b3044");
    depth.addColorStop(1, "#040e23");
    ctx.fillStyle = depth;
    ctx.fillRect(0, 0, 96, 54);

    let seed = 72122;
    function random() {
        seed ^= seed << 13;
        seed ^= seed >>> 17;
        seed ^= seed << 5;
        return (seed >>> 0) / 4294967296;
    }
    // Bilinear velocity in px/s. Rescale along the tangent to step < 1 cell.
    let dx, dy, speed;
    function sample(x, y) {
        if (x <= 0 || x >= 95 || y <= 0 || y >= 53) {
            dx = dy = speed = 0;
            return;
        }
        const col = Math.floor(x), row = Math.floor(y);
        const i = 2 * (row * 96 + col);
        const s = x - col, t = y - row;
        const a = (1-s)*(1-t), b = s*(1-t), c = (1-s)*t, d = s*t;
        const u = a*velocity[i] + b*velocity[i+2] + c*velocity[i+192] + d*velocity[i+194];
        const v = a*velocity[i+1] + b*velocity[i+3] + c*velocity[i+193] + d*velocity[i+195];
        speed = Math.sqrt(u*u + v*v);
        const scale = 1 / (170 + speed);
        dx = u * scale;
        dy = v * scale;
    }
    // Trace both halves by the midpoint rule. The bright end points downstream.
    for (let row = 0; row < 27; ++row) for (let col = 0; col < 48; ++col) {
        const sx = (col + random()) * 2, sy = (row + random()) * 2, tint = random();
        sample(sx, sy);
        if (speed < 1) continue;
        const light = speed / (speed + 55);
        ctx.strokeStyle = tint < .08 ? "#ffc077" : tint < .27 ? "#defffb" : "#36e4dd";
        for (let sign = -1; sign <= 1; sign += 2) {
            let x = sx, y = sy;
            ctx.beginPath();
            ctx.moveTo(x, y);
            for (let k = 0; k < 5; ++k) {
                sample(x, y);
                sample(x + sign*dx*.5, y + sign*dy*.5);
                x += sign * dx;
                y += sign * dy;
                ctx.lineTo(x, y);
            }
            ctx.globalAlpha = light * (sign < 0 ? .38 : 1);
            ctx.lineWidth = sign < 0 ? .085 : .10;
            ctx.stroke();
        }
    }
    ctx.restore();
}
