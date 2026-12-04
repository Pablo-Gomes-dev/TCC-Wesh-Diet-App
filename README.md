# Welcome to your Expo app 👋

## Cálculo nutricional dos planos

O backend tenta calcular a composição nutricional usando a importação TACO aprovada. A IA propõe alimentos e porções; os totais são calculados novamente ao gerar, editar e aprovar um plano, sem reutilizar totais enviados pelo aplicativo ou pela IA. Uma falha exclusivamente nutricional não bloqueia a gravação ou a aprovação: o plano recebe `nutricao.status: "erro"`, sem totais, com aviso persistente nas telas do nutricionista e do paciente. Quando calculado, o status é `calculado`.

- Para calcular, cada item deve informar `codigo_taco`, `quantidade` positiva e `unidade: "g"`. Medidas caseiras não têm conversão automática. Sem catálogo disponível, a IA gera o rascunho com códigos nulos e sem cálculos; o aviso acompanha o plano.
- Cada substituição informa `codigo_taco_substituto`, `quantidade_substituto`, `unidade_substituto: "g"` e `indice_item_original` (posição do item na refeição, começando em zero). Ela substitui apenas esse item.
- O cálculo utiliza `valor por 100 g × gramas / 100`, com `Decimal`. As somas usam valores sem arredondamento; a saída é arredondada para duas casas decimais.
- `nutricao.valores` aparece por item, refeição e plano. Calorias usam `energia_kcal` da TACO; os demais nutrientes mantêm as unidades indicadas nos nomes dos campos (`g`, `mg`, `mcg`, `kj`).
- Nutrientes ausentes permanecem `null`; se qualquer item não tiver um nutriente, o total desse nutriente fica indisponível, com indicação em `nutrientes_indisponiveis` e `completo: false`.
- As substituições têm cálculo próprio e `diferenca_nutricional` (substituto menos item original). Elas não entram no total diário. O backend não afirma equivalência nem ajusta porções para atingir metas energéticas.
- Os resultados são gravados em `conteudo_json`, com versão do cálculo e IDs das importações TACO, sem migração adicional de banco.
- Planos antigos continuam consultáveis. Ao editar ou aprovar, o backend tenta calcular; sem códigos ou porções calculáveis, preserva o plano e registra o aviso. Nenhuma conversão de dados antigos é presumida.
- Erros nas consultas nutricionais são isolados em uma transação/savepoint, para permitir a gravação do aviso. Falhas de autorização, consentimento, estrutura do plano, geração da IA ou gravação no banco continuam sendo erros. Uma nova tentativa bem-sucedida substitui o aviso pelos resultados calculados.

Testes sem banco e sem chamadas à IA, a partir da raiz com o ambiente do backend:

```powershell
Backend/.venv/Scripts/python.exe -m pytest Backend/test_nutricao.py Backend/test_planos.py -q
```

This is an [Expo](https://expo.dev) project created with [`create-expo-app`](https://www.npmjs.com/package/create-expo-app).

## Get started

1. Install dependencies

   ```bash
   npm install
   ```

2. Start the app

   ```bash
   npx expo start
   ```

In the output, you'll find options to open the app in a

- [development build](https://docs.expo.dev/develop/development-builds/introduction/)
- [Android emulator](https://docs.expo.dev/workflow/android-studio-emulator/)
- [iOS simulator](https://docs.expo.dev/workflow/ios-simulator/)
- [Expo Go](https://expo.dev/go), a limited sandbox for trying out app development with Expo

You can start developing by editing the files inside the **app** directory. This project uses [file-based routing](https://docs.expo.dev/router/introduction).

## Get a fresh project

When you're ready, run:

```bash
npm run reset-project
```

This command will move the starter code to the **app-example** directory and create a blank **app** directory where you can start developing.

## Learn more

To learn more about developing your project with Expo, look at the following resources:

- [Expo documentation](https://docs.expo.dev/): Learn fundamentals, or go into advanced topics with our [guides](https://docs.expo.dev/guides).
- [Learn Expo tutorial](https://docs.expo.dev/tutorial/introduction/): Follow a step-by-step tutorial where you'll create a project that runs on Android, iOS, and the web.

## Join the community

Join our community of developers creating universal apps.

- [Expo on GitHub](https://github.com/expo/expo): View our open source platform and contribute.
- [Discord community](https://chat.expo.dev): Chat with Expo users and ask questions.
