/* Independent executable evaluator: preserve binary64 products and grouping. */
#include <stdio.h>

int main(void) {
    double x, y, z, t, u, v;
    int n;
    while ((n = scanf("%lf %lf %lf %lf %lf %lf", &x, &y, &z, &t, &u, &v)) == 6) {
        volatile double a = x * y, b = z * t, c = u * v;
        volatile double left = a + b, right = c + b;
        printf("%d %d\n", (left + c) > 0.0, (right + a) > 0.0);
    }
    return n == EOF ? 0 : 1;
}
