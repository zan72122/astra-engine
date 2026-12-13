if (id == 8) {
  // Curved film. x = initial phase, y = time, z = radius in logical pixels.
  float d = sqrt(r);
  float z = sqrt(max(0., 1. - 1.21 * r));
  float edge = (.909 - d) * c.z;
  float aa = max(.65, fwidth(edge));
  float inside = smoothstep(-aa, aa, edge);
  float drift = c.y + c.x * 6.283;
  float wave = sin(uv.x * 6. + 2. * uv.y + drift);
  float phase = 6.9 * z + 2.8 * uv.y - 2.6 * uv.x + c.x * 9.
              + .93 * sin(uv.y * 7. + drift + .42 * wave) + .52 * wave;
  vec3 film = .51 + .49 * cos(phase + vec3(0., 4.18879, 2.0944));
  vec3 band = .52 + .48 * cos(1.45 * phase + vec3(.8, 2.8944, 4.9888));
  film = vec3(film.r + .16 * film.g, film.g * .84, film.b + .38 * film.g);
  float fresnel = (1. - z) * (1. - z);
  float rim = exp2(-2.6 * edge * edge / (aa * aa + .56));
  float sheen = exp2(-270. * (z - .44) * (z - .44));
  float side = uv.x * .83 - uv.y * .56;
  float key = exp2(-24. * side * side) * max(0., -uv.y);
  float bounce = exp2(-8. * (side - .18) * (side - .18)) * max(0., uv.y);
  float soft = exp2(-14. * (z - .54) * (z - .54));
  vec2 h = uv + vec2(.26,.64);
  vec2 h2 = uv + vec2(.12,.68);
  float highlight = key * (2.8 * sheen + .38 * soft) + 1.3 * bounce * sheen
                  + 2.2 * exp2(-265. * dot(h,h)) + 1.7 * exp2(-750. * dot(h2,h2));
  float stripes = sin(phase * 3.7 + 2. * wave);
  vec3 light = inside * (vec3(.015,.025,.073) + film * (.035 + .79 * fresnel)
             + band * (.36 * sheen + .14 * soft) + film * (.11 + .063 * stripes) * soft
             + vec3(1.,.99,.95) * highlight);
  light += (.37 + .72 * film) * rim + .14 * film * exp2(-.095 * edge * edge);
  outColor = lightLayer(light * c.a, inside * .42);
  return;
} else if (id == 9) {
  float d = sqrt(r) - .89;
  a = 1.12 * exp2(-3700. * d * d) + .32 * exp2(-200. * d * d);
  col = mix(c.rgb, vec3(1.), .55);
} else if (id == 10) {
  float k = sqrt(q.x) + sqrt(q.y);
  a = 1. - smoothstep(.88, 1.06, k);
  a += .42 * exp2(-r * 6.);
  col += vec3(.21,.28,.4) * exp2(-r * 28.);
} else if (id == 11) {
  // Gilded centre star, with four shorter diagonal rays.
  vec2 s = abs(vec2(uv.x + uv.y, uv.x - uv.y)) * .707;
  float k = min(sqrt(q.x * 1.35) + sqrt(q.y), (sqrt(s.x) + sqrt(s.y)) * 1.52);
  float border = 1. - smoothstep(.96, 1., k);
  float facet = smoothstep(-.025,.025,(q.y - q.x) * sign(uv.x * uv.y));
  col = mix(vec3(1.,.47,.09), vec3(1.,.85,.38), facet);
  col = mix(col, vec3(1.,.95,.76), smoothstep(.855,.93,k));
  col += vec3(.5,.6,.78) * exp2(-r * 70.);
  a = border + .38 * exp2(-r * 8.);
}
