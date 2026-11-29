#include <stdio.h>
int main(void) {
    int numero, soma = 0;
    printf("Digite um numero inteiro: ");
    if (scanf("%d", &numero) != 1) return 1;
    int temp = numero < 0 ? -numero : numero;
  
  while (temp != 0) {
        soma += temp % 10;
        temp /= 10;}
  
    printf("A soma dos digitos é %d\n", soma);
    return 0;}
