#include <stdio.h>
#include <ctype.h>

int main(void) {
    char texto[256];
    int total = 0;
   printf("Digite uma linha de texto, por favor: ");
    
  if (!fgets(texto, sizeof(texto), stdin)) return 1;
    for (int i = 0; texto[i] != '\0'; i++) {
        char c = (char)tolower((unsigned char)texto[i]);
        if (c == 'a' || c == 'e' || c == 'i' || c == 'o' || c == 'u')
            total++;}
  
    printf("A quantidade de vogais é %d\n", total);
    return 0;}
