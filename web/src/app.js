import { useEffect, useState } from 'react';
import { supabase } from './config/supabase'; // Ajuste o caminho se sua pasta se chamar diferente

function App() {
  const [ongs, setOngs] = useState([]);
  const [erro, setErro] = useState(null);

  useEffect(() => {
    // Função assíncrona para buscar os dados
    async function buscarOngs() {
      // É aqui que a mágica acontece. Equivalente a "SELECT * FROM ongs"
      const { data, error } = await supabase
        .from('ongs')
        .select('*');

      if (error) {
        console.error("Erro ao buscar:", error);
        setErro(error.message);
      } else {
        setOngs(data);
      }
    }

    buscarOngs();
  }, []);

  return (
    <div style={{ padding: '20px', fontFamily: 'sans-serif' }}>
      <h1>Teste de Conexão - PetScore</h1>
      
      {erro && <p style={{ color: 'red' }}>Erro: {erro}</p>}

      <h2>ONGs Cadastradas:</h2>
      {ongs.length === 0 && !erro ? (
        <p>Carregando...</p>
      ) : (
        <ul>
          {ongs.map((ong) => (
            <li key={ong.id}>{ong.nome}</li>
          ))}
        </ul>
      )}
    </div>
  );
}

export default App;