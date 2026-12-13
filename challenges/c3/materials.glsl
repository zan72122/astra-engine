// C3 film is premultiplied. All other NagiFX sprites use zero coverage (add light).
if (id == 8) {
  float d = sqrt(r);
  float z = sqrt(max(0., 1. - 1.21 * r));
  float edge = (.909 - d) * c.z;
  float aa = max(.65, fwidth(edge));
  float inside = smoothstep(-aa, aa, edge);
  float drift = c.y + c.x * 6.283;
  float wave = sin(uv.x * 5.2 + 2. * uv.y + drift) * .28;
  float phase = 5.8 * z + 2.8 * uv.y - 2.3 * uv.x + c.x * 7.
              + sin(uv.y * 7. + drift) * .55 + wave;
  vec3 film = .53 + .47 * cos(phase + vec3(0., 4.18879, 2.0944));
  vec3 band = .52 + .48 * cos(1.25 * phase + vec3(.8, 2.8944, 4.9888));
  float fresnel = pow(1. - z, 1.5);
  float rim = exp2(-2. * edge * edge / (aa * aa + .6));
  float sheen = exp2(-55. * (z - .42) * (z - .42));
  float side = uv.x * .83 - uv.y * .56;
  float key = exp2(-26. * side * side) * max(0., -uv.y);
  float bounce = exp2(-13. * (side - .17) * (side - .17)) * max(0., uv.y);
  float soft = exp2(-8. * pow(abs(z - .54), 2.));
  vec2 h = uv + vec2(.31,.59);
  vec2 h2 = uv + vec2(.16,.64);
  float highlight = key * (2.1 * sheen + .22 * soft) + .9 * bounce * sheen
                  + .92 * exp2(-180. * dot(h,h)) + .95 * exp2(-660. * dot(h2,h2));
  vec3 light = inside * (vec3(.018,.018,.076) + film * (.07 + .65 * fresnel)
             + band * (.23 * sheen + .14 * soft) + vec3(1.,.96,.9) * highlight);
  light += (.44 + .76 * film) * rim + .18 * film * exp2(-.1 * edge * edge);
  outColor = vec4(light * c.a, inside * .48);
  return;
} else if (id == 9) {
  float d = sqrt(r) - .89;
  a = 1.12 * exp2(-3700. * d * d) + .32 * exp2(-200. * d * d);
  col = mix(c.rgb, vec3(1.), .55);
} else if (id == 10) {
  // A pointed four-ray star with a warm heart.
  float k = sqrt(q.x) + sqrt(q.y);
  a = 1. - smoothstep(.88, 1.06, k);
  a += .42 * exp2(-r * 6.);
  col += vec3(.21,.28,.4) * exp2(-r * 28.);
}
