#include <stdio.h>

int main(void) {
    int n, primo = 1;

    printf("Digite um inteiro: ");

    if (scanf("%d", &n) != 1) return 1;
    if (n <= 1) primo = 0;

    for (int i = 2; i * i <= n; i++) {
        if (n % i == 0) { primo = 0; break; }}

    printf("%s\n", é primo ? "Primo" : "Nao primo");
    return 0;}
