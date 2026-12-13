if (mood == 3) {
  vec2 p = q * vec2(1.45, 1.);
  float bend = p.y - .43 * p.x + .075 * sin(5.4 * p.x);
  float haze = exp2(-5. * p.x * p.x - 13. * bend * bend);
  float blue = exp2(-10. * (p.x - .36) * (p.x - .36) - 24. * bend * bend);
  float rose = exp2(-14. * (p.x + .34) * (p.x + .34) - 25. * bend * bend);
  col = vec3(.018,.026,.083) + vec3(.064,.041,.158) * a
      + vec3(.075,.062,.15) * haze + vec3(.008,.103,.126) * blue
      + vec3(.126,.02,.085) * rose;
}
