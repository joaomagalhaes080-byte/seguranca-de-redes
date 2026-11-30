#include <stdio.h>
int main(void) {
    int numero, soma = 0;
    printf("Digite um numero inteiro: ");
    if (scanf("%d", &numero) != 1) return 1;
    /* A magnitude em unsigned também representa o módulo de INT_MIN. */
    unsigned int temp = numero < 0 ? 0U - (unsigned int)numero : (unsigned int)numero;
  
  while (temp != 0) {
        soma += (int)(temp % 10U);
        temp /= 10U;}
  
    printf("A soma dos digitos é %d\n", soma);
    return 0;}
