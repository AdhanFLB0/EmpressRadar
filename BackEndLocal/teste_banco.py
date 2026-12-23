
# teste_banco.py

from DAO import LeadDAO


def main():

    print("=== EMPRESS RADAR DATABASE TEST ===")

    dao = LeadDAO()

    print("\n[OK] Banco inicializado.")

    print("\nTotal de registros:")
    print(dao.contar_leads())

    print("\nTeste de conexão:")
    print(dao.banco.testar_conexao())

    # Exibir registros existentes
    print("\nRegistros cadastrados:")

    for lead in dao.listar_leads():

        print(
            f"ID: {lead['id']} | "
            f"Place ID: {lead['place_id']} | "
            f"Status: {lead['status_prospeccao']}"
        )

    print("\n[OK] Testes finalizados.")


if __name__ == "__main__":

    main()
