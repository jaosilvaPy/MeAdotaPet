import Image from "next/image";
import { supabase } from "../services/supabase";
export const dynamic = 'force-dynamic';

export default async function Home() {
  // Busca os dados da tabela 'ongs' diretamente no servidor
  const { data: ongs, error } = await supabase.from('ongs').select('*');
console.log('DATA:', ongs);
console.log('ERROR:', error);

  return (
    <div className="flex flex-col flex-1 items-center justify-center bg-zinc-50 font-sans dark:bg-black min-h-screen">
      <main className="flex flex-1 w-full max-w-3xl flex-col items-center justify-between py-32 px-16 bg-white dark:bg-black sm:items-start">
        <Image
          className="dark:invert h-5 w-[100px]"
          src="/next.svg"
          alt="Next.js logo"
          width={100}
          height={20}
          priority
        />
        
        <div className="flex flex-col items-center gap-6 text-center sm:items-start sm:text-left mt-8 w-full">
          <h1 className="max-w-xs text-3xl font-semibold leading-10 tracking-tight text-black dark:text-zinc-50">
            Teste de Conexão com Supabase
          </h1>
          
          <div className="w-full rounded-lg border border-zinc-200 dark:border-zinc-800 p-6 bg-zinc-50 dark:bg-[#111]">
            <h2 className="text-xl font-medium text-black dark:text-white mb-4">
              ONGs Cadastradas:
            </h2>
            
            {error && (
              <p className="text-red-500 text-sm">Erro ao buscar dados: {error.message}</p>
            )}

            {!error && (!ongs || ongs.length === 0) && (
              <p className="text-zinc-500 text-sm">Nenhuma ONG cadastrada ainda. Insira uma linha no Supabase!</p>
            )}

            {!error && ongs && ongs.length > 0 && (
              <ul className="list-disc list-inside text-zinc-600 dark:text-zinc-400">
                {ongs.map((ong) => (
                  <li key={ong.id}>{ong.nome}</li>
                ))}
              </ul>
            )}
          </div>
        </div>

        <div className="flex flex-col gap-4 text-base font-medium sm:flex-row mt-12 w-full">
          <a
            className="flex h-12 w-full items-center justify-center gap-2 rounded-full bg-foreground px-5 text-background transition-colors hover:bg-[#383838] dark:hover:bg-[#ccc] md:w-[158px]"
            href="https://supabase.com/docs"
            target="_blank"
            rel="noopener noreferrer"
          >
            Docs Supabase
          </a>
        </div>
      </main>
    </div>
  );
}