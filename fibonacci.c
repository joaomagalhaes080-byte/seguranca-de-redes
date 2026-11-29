#include <stdio.h>

int main(void) {
    int n;
    unsigned long long a = 0, b = 1;
    
printf("Quantos termos, de 0 a 93? ");
    
if (scanf("%d", &n) != 1) return 1;    
if (n < 0 || n > 93) return 1;
for (int i = 0; i < n; i++) {
        printf("%llu ", a);
        unsigned long long prox = a + b;
        a = b; b = prox;}

    printf("\n");
    return 0;}
