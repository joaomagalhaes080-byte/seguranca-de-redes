#include <stdio.h>

int main(void) {
    int n;
    unsigned long long f = 1;
    printf("Por favor, digite um inteiro entre 0 e 20: ");
    
    if (scanf("%d", &n) != 1) return 1;
    
    if (n < 0 || n > 20) {
        printf("Valor fora do intervalo.\n");
        return 1;}

    for (int i = 2; i <= n; i++) f *= (unsigned long long)i;
    printf("%d! = %llu\n", n, f);
    return 0;}
